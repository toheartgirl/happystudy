#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v29 — 중국어 발음 오프라인 스프라이트 빌드

edge-tts(zh-CN-XiaoxiaoNeural)로 앱의 모든 data-tts 중국어 텍스트를 합성해
하나의 MP3 스프라이트(assets/zh-sprite.mp3)와 인덱스(data-audio-zh.js)로 묶는다.

  · 텍스트 추출: HSK 단어 · 기초한자 간체(+어문회 추가) · 한자 상세 중국어 단어(zhWords)
    · 사자성어(간체·중국식 대체) · 당시 각 줄 · 교과서 어휘 중국어
  · 합성: edge-tts WordBoundary(단어별 offset/duration)로 각 항목의 정확한 구간을 얻는다.
  · 자르기: 항목 앞뒤로 자연 무음(약 50~100ms + 70~90ms)을 남겨 120~170ms 패딩이 되게 자른다.
  · 인코딩: 모노 22050Hz · 16kbps MP3 (libmp3lame)
  · 인덱스: { "动": [파일번호, 시작ms, 길이ms], ... } → window.HJ_AUDIO_ZH
"""
import asyncio, json, pathlib, hashlib, subprocess, sys, time, random, re, io, wave
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
APP = pathlib.Path('/workspace/work/happystudy/hanja-chinese')
QA = HERE.parent
CACHE = HERE / 'cache'
CACHE.mkdir(parents=True, exist_ok=True)

VOICE = 'zh-CN-XiaoxiaoNeural'
SR = 22050
PRE = 0.010    # WordBoundary offset 앞으로 조금 (실제 소리는 offset보다 50~100ms 늦게 시작)
POST = 0.085   # WordBoundary 끝 뒤로 조금 (실제 소리는 끝보다 ~15ms 일찍 끝남)
GAP = 0.012    # 옆 항목과 겹치지 않게 최소 간격
BATCH_CHARS = 150
CONCURRENCY = 4
OUT_MP3 = APP / 'assets' / 'zh-sprite.mp3'
OUT_JS = APP / 'data-audio-zh.js'
REPORT = QA / 'audio-build-report.json'


def load_json_after(path, token):
    s = pathlib.Path(path).read_text(encoding='utf-8')
    i = s.index(token) + len(token)
    return json.JSONDecoder().raw_decode(s[i:])[0]


def extract_texts():
    hsk = load_json_after(APP / 'data-hsk.js', 'window.HJ_HSK=')
    hanja = load_json_after(APP / 'data-hanja.js', 'window.HJ_HANJA=')
    rest = load_json_after(APP / 'data-rest.js', 'window.HJ_REST=')
    off = load_json_after(APP / 'data-official.js', 'window.HJ_OFFICIAL_EXTRA=')
    groups = {}
    g = groups['hsk'] = [h['w'] for h in hsk]
    g = groups['hanja_simp'] = [h['simp'] for h in hanja] + [h['simp'] for h in off]
    g = groups['zh_words'] = [z['w'] for h in hanja for z in h.get('zhWords', [])]
    g = groups['idioms'] = [i['simp'] for i in rest['idioms']] + \
        [(i.get('zhAlt') or {}).get('simp', '') for i in rest['idioms']]
    g = groups['poems'] = [l['simp'] for p in rest['poems'] for l in p['lines']]
    g = groups['terms'] = [(t['zh']['w'] if t.get('zh') else t['simp']) for t in rest['terms']]
    ordered = []
    seen = set()
    for k in ['hsk', 'hanja_simp', 'zh_words', 'idioms', 'poems', 'terms']:
        for t in groups[k]:
            t = (t or '').strip()
            if not t or t in seen:
                continue
            seen.add(t)
            ordered.append((t, k))
    # 검증: 텍스트는 한자만 (문장부호·라틴·숫자 없음)
    bad = [t for t, _ in ordered if re.search(r'[^\u3400-\u4dbf\u4e00-\u9fff]', t)]
    if bad:
        raise SystemExit('한자가 아닌 문자가 든 텍스트: %r' % bad[:20])
    return ordered, {k: len(set((x or '').strip() for x in v if (x or '').strip())) for k, v in groups.items()}


def make_batches(texts):
    batches = []
    cur = []
    cur_len = 0
    for t in texts:
        add = len(t) + (1 if cur else 0)
        if cur and cur_len + add > BATCH_CHARS:
            batches.append(cur)
            cur = []
            cur_len = 0
            add = len(t)
        cur.append(t)
        cur_len += add
    if cur:
        batches.append(cur)
    return batches


def group_bounds(items, bounds):
    """WordBoundary 목록을 항목별 (startSec, endSec)로 묶는다. 경계 텍스트가 항목과 1:1로 맞아야 한다."""
    bi = 0
    out = []
    for it in items:
        acc = ''
        first = None
        last = None
        while bi < len(bounds) and len(acc) < len(it):
            o, d, t = bounds[bi]
            bi += 1
            if first is None:
                first = o
            acc += t
            last = (o, d)
        if acc != it or first is None:
            return None
        out.append((first / 1e7, (last[0] + last[1]) / 1e7))
    if bi != len(bounds):
        return None
    return out


async def synth(text, tries=6):
    import edge_tts
    last = None
    for attempt in range(tries):
        try:
            comm = edge_tts.Communicate(text, VOICE, boundary='WordBoundary')
            audio = []
            bounds = []
            async for ch in comm.stream():
                if ch['type'] == 'audio':
                    audio.append(ch['data'])
                elif ch['type'] == 'WordBoundary':
                    bounds.append([ch['offset'], ch['duration'], ch['text']])
            if not audio or not bounds:
                raise RuntimeError('empty audio/bounds')
            return b''.join(audio), bounds
        except Exception as e:
            last = e
            await asyncio.sleep(min(20, 1.5 * (2 ** attempt)) + random.random() * 0.8)
    raise RuntimeError('synth failed: %r' % (last,))


async def ensure_batch(items, sem, log):
    """한 배치를 합성해 캐시에 저장. WordBoundary가 항목과 안 맞으면 반으로 쪼갠다."""
    key = hashlib.sha1(('。'.join(items)).encode('utf-8')).hexdigest()[:16]
    mp3 = CACHE / (key + '.mp3')
    js = CACHE / (key + '.json')
    if mp3.exists() and js.exists():
        b = json.loads(js.read_text(encoding='utf-8'))
        if b.get('items') == items and b.get('ok') and group_bounds(items, b['bounds']) is not None:
            return
    text = '。'.join(items)
    async with sem:
        data, bounds = await synth(text)
    ok = (len(items) == 1) or (group_bounds(items, bounds) is not None)
    if ok:
        mp3.write_bytes(data)
        js.write_text(json.dumps({'items': items, 'bounds': bounds, 'ok': True}, ensure_ascii=False), encoding='utf-8')
        return
    # 경계가 안 맞으면 항목별로 쪼개 다시
    if len(items) == 1:
        js.write_text(json.dumps({'items': items, 'bounds': bounds, 'ok': False}, ensure_ascii=False), encoding='utf-8')
        log.append({'items': items, 'reason': 'boundary mismatch (single)', 'bounds_text': ''.join(x[2] for x in bounds)})
        return
    log.append({'items': len(items), 'reason': 'boundary mismatch → split'})
    mid = len(items) // 2
    await ensure_batch(items[:mid], sem, log)
    await ensure_batch(items[mid:], sem, log)


def decode_pcm(mp3_bytes):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'pipe:0', '-f', 's16le', '-ac', '1', '-ar', str(SR), 'pipe:1'],
                       input=mp3_bytes, capture_output=True)
    if p.returncode != 0:
        raise RuntimeError('ffmpeg decode failed: ' + p.stderr.decode('utf-8', 'ignore')[:300])
    return np.frombuffer(p.stdout, dtype=np.int16)


def main():
    t0 = time.time()
    texts_k, group_counts = extract_texts()
    texts = [t for t, _ in texts_k]
    kind_of = dict(texts_k)
    print('unique texts:', len(texts), 'chars:', sum(len(t) for t in texts), 'groups:', group_counts, flush=True)

    # ---- 합성 (cached) ----
    batches = make_batches(texts)
    log = []

    async def run():
        sem = asyncio.Semaphore(CONCURRENCY)
        # 큰 배치부터 — 동시에 여러 배치를 합성한다
        tasks = [ensure_batch(b, sem, log) for b in sorted(batches, key=lambda x: -sum(len(s) for s in x))]
        done = 0
        for fut in asyncio.as_completed(tasks):
            try:
                await fut
            except Exception as e:
                log.append({'error': repr(e)})
            done += 1
            if done % 10 == 0:
                print('  batches %d/%d (%.0fs)' % (done, len(tasks), time.time() - t0), flush=True)

    asyncio.run(run())
    print('synth done in %.1fs, split log %d entries' % (time.time() - t0, len(log)), flush=True)

    # ---- 조립 ----
    chunks = []
    index = {}
    spans = {}
    cursor = 0
    total_items = 0
    failed_items = []
    # 원래 texts 순서대로 배치를 다시 따라간다 (make_batches 결과 그대로; 쪼개진 배치는 ensure_batch가 저장한다)
    def collect(items):
        """items 배치(또는 쪼갠 배치)에 해당하는 캐시를 찾고, 없거나 불량이면 더 쪼갠다."""
        nonlocal cursor, total_items
        key = hashlib.sha1(('。'.join(items)).encode('utf-8')).hexdigest()[:16]
        js = CACHE / (key + '.json')
        mp3 = CACHE / (key + '.mp3')
        if js.exists() and mp3.exists():
            b = json.loads(js.read_text(encoding='utf-8'))
            gb = group_bounds(items, b['bounds']) if b.get('ok') else None
            if b.get('items') == items and gb is not None:
                pcm = decode_pcm(mp3.read_bytes())
                n = len(pcm)
                for i, it in enumerate(items):
                    st, en = gb[i]
                    prev_end = gb[i - 1][1] if i > 0 else -1e9
                    next_start = gb[i + 1][0] if i + 1 < len(items) else 1e9
                    cs = max(prev_end + GAP, st - PRE)
                    ce = min(next_start - GAP, en + POST)
                    a = max(0, int(round(cs * SR)))
                    bnd = min(n, int(round(ce * SR)))
                    if bnd - a < int(0.08 * SR):
                        failed_items.append({'text': it, 'why': 'too short clip', 'cs': cs, 'ce': ce})
                        continue
                    clip = pcm[a:bnd]
                    start_ms = int(round(cursor / SR * 1000))
                    dur_ms = int(round(len(clip) / SR * 1000))
                    # 같은 텍스트가 두 번 나오면 처음 것을 유지
                    if it not in index:
                        index[it] = [0, start_ms, dur_ms]
                    spans[it] = (cursor, len(clip))
                    chunks.append(clip)
                    cursor += len(clip)
                    total_items += 1
                return
        if len(items) == 1:
            failed_items.append({'text': items[0], 'why': 'no valid cache'})
            return
        mid = len(items) // 2
        collect(items[:mid])
        collect(items[mid:])

    for b in batches:
        collect(b)
    print('assembled items', total_items, 'index', len(index), 'failed', len(failed_items), 'sec %.1f' % (cursor / SR), flush=True)

    # 원래 순서대로 — 항목별 (텍스트, 시작샘플, 길이샘플)
    ordered_index = {t: index[t] for t in texts if t in index}
    pcm_all = np.concatenate(chunks) if chunks else np.zeros(0, dtype=np.int16)
    tail_sil = np.zeros(int(0.03 * SR), dtype=np.int16)
    src = np.concatenate([pcm_all, tail_sil])
    src_sec = len(src) / SR
    spans_list = [(t, spans[t][0], spans[t][1]) for t in texts if t in spans]
    total_samples = sum(x[2] for x in spans_list)
    # 두 파일로 나눈다 — 피클 미니앱은 파일 하나에 5MB 제한(7.65MB → 3.8MB × 2). 항목 경계에서 절반쯤
    half = total_samples / 2.0
    acc = 0
    k = len(spans_list) - 1
    for i, (t, st, ln) in enumerate(spans_list):
        if acc + ln >= half:
            k = i + 1 if i + 1 < len(spans_list) else i
            break
        acc += ln
    split_sample = spans_list[k][1] if k < len(spans_list) else total_samples
    parts = [(0, 0, split_sample), (1, split_sample, len(src))]
    files = ['assets/zh-sprite-1.mp3', 'assets/zh-sprite-2.mp3']

    def first_onset(x, thr=250):
        i = np.argmax(np.abs(x.astype(np.int32)) > thr)
        return int(i)

    def roundtrip_shift(src_part, dec_part):
        a_src = first_onset(src_part[:SR * 3]); a_dec = first_onset(dec_part[:SR * 3])
        shift = a_dec - a_src
        seg_len = min(SR * 3, len(dec_part) - max(0, shift) - 10, len(src_part) - 10)
        if seg_len > 2000:
            x = src_part[a_src:a_src + seg_len].astype(np.float32)
            y = dec_part[a_src + shift:a_src + shift + seg_len].astype(np.float32)
            if len(x) == len(y):
                cc = np.correlate(y[:seg_len // 2], x[:seg_len // 2], mode='full')
                lag = int(np.argmax(cc)) - (seg_len // 2 - 1)
                if abs(lag) <= 2500:
                    shift += lag
        return shift

    decs = {}
    file_info = []
    shifts = []
    OUT_MP3.parent.mkdir(exist_ok=True)
    for fi, a0, b0 in parts:
        part_src = src[a0:b0]
        raw = HERE / ('_sprite_%d.raw' % fi)
        part_src.tofile(raw)
        out_mp3 = APP / files[fi]
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', str(raw),
                        '-codec:a', 'libmp3lame', '-b:a', '16k', '-ar', str(SR), '-ac', '1', str(out_mp3)], check=True)
        raw.unlink()
        dec = decode_pcm(out_mp3.read_bytes())
        sh = roundtrip_shift(part_src, dec)
        decs[fi] = dec
        shifts.append(int(round(sh / SR * 1000)))
        file_info.append({'file': files[fi], 'bytes': out_mp3.stat().st_size, 'sec': round(len(dec) / SR, 2), 'shiftMs': shifts[-1],
                          'startMs': int(round(a0 / SR * 1000))})
        print('encoded', files[fi], out_mp3.stat().st_size, 'bytes', '%.1fs' % (len(dec) / SR), 'shiftMs', shifts[-1], flush=True)

    # 인덱스: [파일번호, 파일 안 시작ms, 길이ms]
    final_index = {}
    for t, st_s, ln_s in spans_list:
        fi = 0 if st_s < split_sample else 1
        base = parts[fi][1]
        s = int(round((st_s - base) / SR * 1000)) + shifts[fi]
        d = int(round(ln_s / SR * 1000))
        final_index[t] = [fi, s, d]
    ordered_index = {t: final_index[t] for t in texts if t in final_index}

    # 검증: 모든 항목 구간에 소리가 있는지 (RMS · 앞뒤 무음)
    silent = []; rms_list = []; lead_ms = []; trail_ms = []
    for t, (fi, s, d) in ordered_index.items():
        dec_i = decs[fi].astype(np.float32)
        a = int(round(s / 1000 * SR)); b = int(round((s + d) / 1000 * SR))
        if a < 0 or b > len(dec_i):
            silent.append({'text': t, 'why': 'out of range', 's': s, 'd': d, 'fi': fi}); continue
        seg = dec_i[a:b]
        rms = float(np.sqrt(np.mean(seg * seg))) if len(seg) else 0.0
        rms_list.append((rms, t))
        if rms < 150:
            silent.append({'text': t, 'rms': round(rms, 1), 'fi': fi})
        nz = np.where(np.abs(seg) > 300)[0]
        if len(nz):
            lead_ms.append(nz[0] / SR * 1000)
            trail_ms.append((len(seg) - 1 - nz[-1]) / SR * 1000)
    rms_list.sort(); lead_ms.sort(); trail_ms.sort()
    total_ms = max(v[1] + v[2] for v in ordered_index.values())
    print('silent %d / %d · min RMS %.1f (%s)' % (len(silent), len(ordered_index), rms_list[0][0] if rms_list else 0,
                                                   rms_list[0][1] if rms_list else ''), flush=True)

    # ---- data-audio-zh.js ----
    meta = {
        'voice': VOICE, 'files': files, 'sr': SR, 'bitrate': '16k',
        'count': len(ordered_index), 'totalMs': total_ms,
        'shiftMs': shifts, 'version': 'v29',
    }
    body = json.dumps(ordered_index, ensure_ascii=False, separators=(',', ':'))
    js = ('/* 한자 아지트 v29 — 중국어 발음 오프라인 스프라이트 인덱스\n'
          '   생성: qa/hanja-v29/_src/build_audio.py · 음성: Microsoft Edge TTS ' + VOICE + '\n'
          '   형식: { "텍스트": [파일번호, 시작ms, 길이ms], ... } — assets/zh-sprite-1.mp3 · zh-sprite-2.mp3 구간 재생 */\n'
          'window.HJ_AUDIO_ZH_META=' + json.dumps(meta, ensure_ascii=False, separators=(',', ':')) + ';\n'
          'window.HJ_AUDIO_ZH=' + body + ';\n')
    OUT_JS.write_text(js, encoding='utf-8')
    print('wrote', OUT_JS, OUT_JS.stat().st_size, 'bytes', flush=True)

    stats = {
        'uniqueTexts': len(texts), 'chars': sum(len(t) for t in texts), 'groupCounts': group_counts,
        'indexed': len(ordered_index), 'missing': [t for t in texts if t not in ordered_index][:50],
        'failedItems': failed_items[:50], 'splitLog': log[:50],
        'files': file_info, 'mp3Bytes': sum(f['bytes'] for f in file_info),
        'jsBytes': OUT_JS.stat().st_size, 'shiftMs': shifts,
        'silent': silent[:50], 'silentCount': len(silent),
        'rmsMin': round(rms_list[0][0], 1) if rms_list else 0,
        'leadMs': {'min': round(min(lead_ms), 1), 'p10': round(lead_ms[len(lead_ms) // 10], 1), 'median': round(lead_ms[len(lead_ms) // 2], 1)},
        'trailMs': {'min': round(min(trail_ms), 1), 'p10': round(trail_ms[len(trail_ms) // 10], 1), 'median': round(trail_ms[len(trail_ms) // 2], 1)},
        'indexSample': {k: ordered_index[k] for k in list(ordered_index)[:5]},
    }
    REPORT.write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({k: stats[k] for k in ['indexed', 'missing', 'mp3Bytes', 'jsBytes', 'shiftMs', 'silentCount', 'rmsMin', 'leadMs', 'trailMs']}, ensure_ascii=False), flush=True)
    if stats['missing'] or silent or failed_items:
        sys.exit(1)

if __name__ == '__main__':
    main()
