#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v30 — 중국어 발음 오프라인 스프라이트 재빌드

v29 스프라이트의 문제(현정님 제보 2026-12-19):
  · 클립 사이 무음이 0ms(min_gap=-1, median 0)로 딱 붙어 있어 MP3 인코더 딜레이(≈26ms)만큼
    다음 글자 첫소리가 섞여 들리고, <audio> setTimeout 폴링 지연으로 끝이 잘렸다.
  · 클립이 아니라 파일 2개를 통째로 <audio>로 재생해 모바일 WebView에서 seek/autoplay가 불안정했다.

v30 빌드 원칙:
  1. v29 캐시(qa/hanja-v29/_src/cache)의 합성 MP3를 그대로 재사용한다(다시 합성하지 않음 → 목소리 동일).
     새로 채운 zhWords·교정된 간체자만 새 배치로 합성한다.
  2. v29 인덱스의 텍스트 순서(5769개)를 그대로 앞에 두고 새 텍스트를 뒤에 붙여
     기존 배치 해시(내용 해시)가 그대로 맞아떨어지게 한다(캐시 적중 100%).
  3. 클립마다 뒤에 순수 디지털 무음 GAP_SIL=180ms를 끼워 붙인다 →
     인덱스 구간 [start, start+dur] 사이에 최소 180ms 완전 무음.
  4. Web Audio decodeAudioData 메모리 때문에 작은 조각(24개, 각 ≈0.4MB · 5MB 제한 훨씬 아래)으로 나눈다.
     각 조각은 클립 경계에서만 자른다(클립이 조각 사이로 걸치지 않음).
  5. MP3 인코딩 뒤 ffmpeg로 다시 디코딩해 전 클립의 구간 경계(앞 20ms·뒤 20ms 무음, 본문 RMS, 인접 클립 간격)를 검증한다.
"""
import asyncio, json, pathlib, hashlib, subprocess, sys, time, random, re
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
APP = pathlib.Path('/workspace/work/happystudy/hanja-chinese')
QA = HERE.parent
CACHE = pathlib.Path('/workspace/work/happystudy/qa/hanja-v29/_src/cache')
V29_INDEX = HERE / 'audio-v29-index.json'
OUT_JS = APP / 'data-audio-zh.js'
REPORT = QA / 'audio-build-report.json'

VOICE = 'zh-CN-XiaoxiaoNeural'
SR = 22050
PRE = 0.010     # WordBoundary offset 앞 (실제 소리는 offset보다 50~100ms 늦게 시작)
POST = 0.085    # WordBoundary 끝 뒤
GAP = 0.012     # 캐시 안에서 앞 클립 끝과 다음 클립 앞 최소 간격
GAP_SIL = 0.180 # v30: 클립 사이에 끼워 넣는 순수 무음(180ms)
N_CHUNKS = 24
BATCH_CHARS = 150
CONCURRENCY = 4


def load_json_after(path, token):
    s = pathlib.Path(path).read_text(encoding='utf-8')
    i = s.index(token) + len(token)
    return json.JSONDecoder().raw_decode(s[i:])[0]


def extract_current_groups():
    hsk = load_json_after(APP / 'data-hsk.js', 'window.HJ_HSK=')
    hanja = load_json_after(APP / 'data-hanja.js', 'window.HJ_HANJA=')
    rest = load_json_after(APP / 'data-rest.js', 'window.HJ_REST=')
    off = load_json_after(APP / 'data-official.js', 'window.HJ_OFFICIAL_EXTRA=')
    groups = {}
    groups['hsk'] = [h['w'] for h in hsk]
    groups['hanja_simp'] = [h['simp'] for h in hanja] + [h['simp'] for h in off]
    groups['zh_words'] = [z['w'] for h in hanja for z in h.get('zhWords', [])]
    groups['idioms'] = [i['simp'] for i in rest['idioms']] + [(i.get('zhAlt') or {}).get('simp', '') for i in rest['idioms']]
    groups['poems'] = [l['simp'] for p in rest['poems'] for l in p['lines']]
    groups['terms'] = [(t['zh']['w'] if t.get('zh') else t['simp']) for t in rest['terms']]
    return groups


def build_text_list():
    old = json.loads(V29_INDEX.read_text(encoding='utf-8'))
    old_set = set(old)
    groups = extract_current_groups()
    new = []
    seen_new = set()
    for k in ['hsk', 'hanja_simp', 'zh_words', 'idioms', 'poems', 'terms']:
        for t in groups[k]:
            t = (t or '').strip()
            if not t or t in old_set or t in seen_new:
                continue
            seen_new.add(t)
            new.append((t, k))
    texts = list(old) + [t for t, _ in new]
    bad = [t for t in texts if re.search(r'[^\u3400-\u4dbf\u4e00-\u9fff]', t)]
    if bad:
        raise SystemExit('한자가 아닌 문자가 든 텍스트: %r' % bad[:20])
    return texts, new


def make_batches(texts):
    batches, cur, cur_len = [], [], 0
    for t in texts:
        add = len(t) + (1 if cur else 0)
        if cur and cur_len + add > BATCH_CHARS:
            batches.append(cur); cur = []; cur_len = 0; add = len(t)
        cur.append(t); cur_len += add
    if cur:
        batches.append(cur)
    return batches


def group_bounds(items, bounds):
    bi = 0
    out = []
    for it in items:
        acc = ''; first = None; last = None
        while bi < len(bounds) and len(acc) < len(it):
            o, d, t = bounds[bi]; bi += 1
            if first is None:
                first = o
            acc += t; last = (o, d)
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
            audio, bounds = [], []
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
    key = hashlib.sha1(('。'.join(items)).encode('utf-8')).hexdigest()[:16]
    mp3 = CACHE / (key + '.mp3'); js = CACHE / (key + '.json')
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
    return np.frombuffer(p.stdout, dtype=np.int16).copy()


def first_onset(x, thr=250):
    return int(np.argmax(np.abs(x.astype(np.int32)) > thr))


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


def rms(a):
    a = a.astype(np.float32)
    return float(np.sqrt(np.mean(a * a))) if len(a) else 0.0


def main():
    t0 = time.time()
    texts, new = build_text_list()
    print('texts', len(texts), 'old', len(texts) - len(new), 'new', len(new), 'new samples', [t for t, _ in new[:8]], flush=True)

    batches = make_batches(texts)
    log = []
    new_keys = set()
    for b in batches:
        key = hashlib.sha1(('。'.join(b)).encode('utf-8')).hexdigest()[:16]
        if not ((CACHE / (key + '.json')).exists() and (CACHE / (key + '.mp3')).exists()):
            new_keys.add(key)

    async def run():
        sem = asyncio.Semaphore(CONCURRENCY)
        tasks = [ensure_batch(b, sem, log) for b in sorted(batches, key=lambda x: -sum(len(s) for s in x))]
        done = 0
        for fut in asyncio.as_completed(tasks):
            try:
                await fut
            except Exception as e:
                log.append({'error': repr(e)})
            done += 1
            if done % 20 == 0:
                print('  batches %d/%d (%.0fs)' % (done, len(tasks), time.time() - t0), flush=True)

    asyncio.run(run())
    print('synth done in %.1fs, split log %d entries' % (time.time() - t0, len(log)), flush=True)

    # ---- 클립 모으기 (캐시 PCM → 클립, 클립 사이에 GAP_SIL 순수 무음) ----
    clips = []   # (text, pcm np.int16 array)
    failed = []

    def collect(items):
        key = hashlib.sha1(('。'.join(items)).encode('utf-8')).hexdigest()[:16]
        js = CACHE / (key + '.json'); mp3 = CACHE / (key + '.mp3')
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
                    a = max(0, int(round(cs * SR))); bnd = min(n, int(round(ce * SR)))
                    if bnd - a < int(0.08 * SR):
                        failed.append({'text': it, 'why': 'too short clip', 'cs': cs, 'ce': ce})
                        continue
                    clips.append((it, pcm[a:bnd]))
                return
        if len(items) == 1:
            failed.append({'text': items[0], 'why': 'no valid cache'})
            return
        mid = len(items) // 2
        collect(items[:mid]); collect(items[mid:])

    for b in batches:
        collect(b)
    print('clips', len(clips), 'failed', len(failed), flush=True)

    # 텍스트 순서대로 (캐시 순서가 아니라 texts 순서)
    by_text = {}
    for t, c in clips:
        if t not in by_text:
            by_text[t] = c
    missing = [t for t in texts if t not in by_text]
    if missing:
        raise SystemExit('missing clips: %r' % missing[:20])

    sil = np.zeros(int(round(GAP_SIL * SR)), dtype=np.int16)
    pieces = []
    spans = []
    cursor = 0
    for t in texts:
        c = by_text[t]
        spans.append((t, cursor, len(c)))
        pieces.append(c); pieces.append(sil)
        cursor += len(c) + len(sil)
    src = np.concatenate(pieces + [np.zeros(int(0.03 * SR), dtype=np.int16)])
    print('assembled %.1fs (clips %.1fs + gaps %.1fs)' % (len(src) / SR, sum(ln for _, _, ln in spans) / SR,
                                                          len(sil) * len(spans) / SR), flush=True)

    # ---- 24조각으로 분할(클립 경계에서만) ----
    total = sum(ln for _, _, ln in spans)
    target = total / N_CHUNKS
    bounds = []
    start_idx = 0
    acc = 0
    for i, (t, st, ln) in enumerate(spans):
        acc += ln
        if len(bounds) < N_CHUNKS - 1 and acc >= target * (len(bounds) + 1):
            bounds.append((start_idx, i + 1)); start_idx = i + 1
    bounds.append((start_idx, len(spans)))
    print('chunks', len(bounds), [b[1] - b[0] for b in bounds], flush=True)

    files = []
    chunk_info = []
    decs = {}
    OUT_JS.parent.mkdir(exist_ok=True)
    for k, (a, b) in enumerate(bounds):
        c_start = spans[a][1]
        last_t, last_st, last_ln = spans[b - 1]
        c_end = last_st + last_ln + len(sil)   # 조각 끝에도 무음 여백을 포함(경계 안전)
        part = src[c_start:c_end]
        raw = HERE / ('_chunk_%02d.raw' % k)
        part.tofile(raw)
        name = 'assets/zh-chunk-%02d.mp3' % (k + 1)
        out_mp3 = APP / name
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', str(raw),
                        '-codec:a', 'libmp3lame', '-b:a', '16k', '-ar', str(SR), '-ac', '1', str(out_mp3)], check=True)
        raw.unlink()
        dec = decode_pcm(out_mp3.read_bytes())
        sh = roundtrip_shift(part, dec)
        decs[k] = dec
        shift_ms = int(round(sh / SR * 1000))
        files.append(name)
        chunk_info.append({'file': name, 'bytes': out_mp3.stat().st_size, 'sec': round(len(dec) / SR, 2), 'shiftMs': shift_ms,
                           'firstSpan': a, 'lastSpan': b - 1})
        print('encoded', name, out_mp3.stat().st_size, 'bytes', '%.1fs' % (len(dec) / SR), 'shiftMs', shift_ms, flush=True)

    # ---- 인덱스 [조각번호, 조각 안 시작ms, 길이ms] ----
    final_index = {}
    owners = {}
    for k, (a, b) in enumerate(bounds):
        base = spans[a][1]
        for t, st, ln in spans[a:b]:
            s = int(round((st - base) / SR * 1000)) + chunk_info[k]['shiftMs']
            d = int(round(ln / SR * 1000))
            final_index[t] = [k, s, d]
            owners[t] = k
    ordered_index = {t: final_index[t] for t in texts}

    # ---- 검증: MP3 디코딩 파형으로 모든 클립 경계·간격·본문 확인 ----
    problems = []
    min_gap = 10 ** 9
    gap_rms_max = 0.0
    lead20_rms_max = 0.0
    trail20_rms_max = 0.0
    body_rms_min = 10 ** 9
    samples = []
    prev_by_chunk = {k: None for k in range(len(bounds))}
    ordered_spans = [(t, st, ln) for t, st, ln in spans]
    for idx, (t, st, ln) in enumerate(ordered_spans):
        k, s, d = ordered_index[t]
        dec = decs[k]
        a = int(round(s / 1000 * SR)); b = int(round((s + d) / 1000 * SR))
        if a < 0 or b > len(dec):
            problems.append({'text': t, 'why': 'out of range', 'k': k, 's': s, 'd': d}); continue
        seg = dec[a:b]
        body = rms(seg); body_rms_min = min(body_rms_min, body)
        lead = dec[max(0, a - int(0.02 * SR)):a]
        trail = dec[b:min(len(dec), b + int(0.02 * SR))]
        lead20_rms_max = max(lead20_rms_max, rms(lead))
        trail20_rms_max = max(trail20_rms_max, rms(trail))
        if body < 150:
            problems.append({'text': t, 'why': 'silent body', 'rms': round(body, 1)})
        if rms(lead) > 260:
            problems.append({'text': t, 'why': 'lead 20ms not silent', 'rms': round(rms(lead), 1)})
        if rms(trail) > 260:
            problems.append({'text': t, 'why': 'trail 20ms not silent', 'rms': round(rms(trail), 1)})
        if idx + 1 < len(ordered_spans):
            t2, st2, ln2 = ordered_spans[idx + 1]
            k2, s2, d2 = ordered_index[t2]
            if k2 == k:
                gap_ms = s2 - (s + d)
                min_gap = min(min_gap, gap_ms)
                ga = int(round((s + d) / 1000 * SR)); gb2 = int(round(s2 / 1000 * SR))
                if gb2 > ga:
                    gap_rms_max = max(gap_rms_max, rms(dec[ga:gb2]))
                if gap_ms < 100:
                    problems.append({'text': t, 'next': t2, 'why': 'gap < 100ms', 'gap_ms': gap_ms})
            else:
                # 조각 경계: 앞 조각 끝(무음 포함)과 다음 조각 첫 클립은 독립 파일이라 겹치지 않음
                gap_ms = -1
        if idx % 137 == 0 and len(samples) < 24:
            samples.append({'text': t, 'chunk': k, 'start_ms': s, 'dur_ms': d, 'bodyRms': round(body, 1),
                            'lead20Rms': round(rms(lead), 1), 'trail20Rms': round(rms(trail), 1)})

    print('verify: problems %d · min gap %.0fms · gap rms max %.1f · lead20 max %.1f · trail20 max %.1f · body min %.0f' % (
        len(problems), min_gap, gap_rms_max, lead20_rms_max, trail20_rms_max, body_rms_min), flush=True)

    max_bytes = max(c['bytes'] for c in chunk_info)
    meta = {'voice': VOICE, 'files': files, 'sr': SR, 'bitrate': '16k', 'count': len(ordered_index),
            'totalMs': max(v[1] + v[2] for v in ordered_index.values()), 'gapSilMs': int(GAP_SIL * 1000),
            'chunks': len(files), 'version': 'v30'}
    body = json.dumps(ordered_index, ensure_ascii=False, separators=(',', ':'))
    js = ('/* 한자 아지트 v30 — 중국어 발음 오프라인 스프라이트 인덱스\n'
          '   생성: qa/hanja-v30/_src/build_audio_v30.py · 음성: Microsoft Edge TTS ' + VOICE + '\n'
          '   형식: { "텍스트": [조각번호, 조각 안 시작ms, 길이ms], ... } — assets/zh-chunk-01..%02d.mp3 구간 재생\n'
          '   v30: 클립 사이 순수 무음 %dms · Web Audio(AudioBufferSourceNode.start(0,s,d)) 재생용 조각 분할 */\n' % (len(files), int(GAP_SIL * 1000))
          + 'window.HJ_AUDIO_ZH_META=' + json.dumps(meta, ensure_ascii=False, separators=(',', ':')) + ';\n'
          + 'window.HJ_AUDIO_ZH=' + body + ';\n')
    OUT_JS.write_text(js, encoding='utf-8')

    stats = {
        'uniqueTexts': len(texts), 'oldTexts': len(texts) - len(new), 'newTexts': [t for t, _ in new],
        'indexed': len(ordered_index), 'missing': missing[:50], 'failedItems': failed[:20], 'splitLog': log[:20],
        'files': chunk_info, 'mp3Bytes': sum(c['bytes'] for c in chunk_info), 'maxChunkBytes': max_bytes,
        'jsBytes': OUT_JS.stat().st_size, 'gapSilMs': int(GAP_SIL * 1000),
        'minGapMs': int(min_gap), 'gapRmsMax': round(gap_rms_max, 1), 'lead20RmsMax': round(lead20_rms_max, 1),
        'trail20RmsMax': round(trail20_rms_max, 1), 'bodyRmsMin': round(body_rms_min, 1),
        'problems': problems[:50], 'problemCount': len(problems), 'samples': samples,
        'indexSample': {t: ordered_index[t] for t in texts[:6] + [t for t, _ in new[:4]]},
    }
    REPORT.write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding='utf-8')
    print('wrote', OUT_JS, OUT_JS.stat().st_size, 'bytes · mp3', stats['mp3Bytes'], 'bytes · max chunk', max_bytes, flush=True)
    if problems or failed:
        sys.exit(1)


if __name__ == '__main__':
    main()
