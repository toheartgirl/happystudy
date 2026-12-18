# -*- coding: utf-8 -*-
"""v28 단계별 검수 시트 생성 + 대조 수치 — 배포되는 data-strokes-kr.js 를 그대로 읽어 만든다.

산출:
  shots/step-<글자>.png       글자별 1획…마지막 획 (내 자료 | 네이버 사전 필순) 나란히
  shots/sheet-00-overview.png 13자 완성 자형 + 획 번호 모음
  results-sheets.json         글자별 획수·순서 일치·중심선 거리 수치
"""
import sys, json, re, gzip, base64, asyncio, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/hanja-v27/_src')
sys.path.insert(0, '/workspace/work/happystudy/qa/hanja-v28/_src')
import nav, sheet
from krlib import load_D

HERE = pathlib.Path('/workspace/work/happystudy/qa/hanja-v28')
SHOTS = HERE / 'shots'
KRJS = pathlib.Path('/workspace/work/happystudy/hanja-chinese/data-strokes-kr.js')
CHARS = ['慨', '槪', '旣', '屛', '殺', '御', '與', '譽', '爵', '奬', '響', '戱', '隣']
EXPECT = {'慨': 14, '槪': 15, '旣': 11, '屛': 11, '殺': 11, '御': 12,
          '與': 14, '譽': 21, '爵': 18, '奬': 14, '響': 22, '戱': 16, '隣': 15}


def load_kr():
    s = KRJS.read_text(encoding='utf-8')
    b64 = re.search(r'HJ_STROKES_KR_GZ="([^"]+)"', s).group(1)
    return json.loads(gzip.decompress(base64.b64decode(b64)))


def numbered_svg(ch, S, M, cell=210):
    """완성 자형 + 획 시작점 번호"""
    ps = ''.join(f'<path d="{d}" fill="#1a1a1a"/>' for d in S)
    nums = []
    for i, m in enumerate(M, 1):
        x, y = m[0][0], 900 - m[0][1]
        nums.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="26" fill="#ff3b30" opacity=".92"/>'
                    f'<text x="{x:.0f}" y="{y + 9:.0f}" font-size="30" fill="#fff" text-anchor="middle" '
                    f'font-family="sans-serif" font-weight="700">{i}</text>')
    return (f'<svg viewBox="0 0 1024 1024" width="{cell}" height="{cell}">'
            f'<rect width="1024" height="1024" fill="#fff"/>'
            f'<g transform="translate(0,900) scale(1,-1)">{ps}</g>{"".join(nums)}</svg>')


def overview_html(data, cell=210):
    cells = []
    for c in CHARS:
        S, M = data[c][0], data[c][1]
        cells.append(f'<div class="cell"><div class="lbl"><b>{c}</b> {len(S)}획</div>{numbered_svg(c, S, M, cell)}</div>')
    return f'''<!doctype html><meta charset="utf-8"><style>
body{{margin:0;background:#fff;font-family:-apple-system,"Noto Sans KR",sans-serif;padding:10px}}
.hd{{font-size:17px;margin:0 0 8px}} .sub{{font-size:12px;color:#666;margin:0 0 10px}}
.grid{{display:flex;flex-wrap:wrap;gap:8px}}
.cell{{border:1px solid #d7d7d7;border-radius:10px;padding:4px;display:flex;flex-direction:column;align-items:center}}
.lbl{{font-size:13px;color:#333}}
</style>
<div class="hd">한자 아지트 v28 — 남은 12자 + 어문회 隣 · 한국 정자 획순 완성 (13자)</div>
<div class="sub">번호 = 그 획을 긋는 순서(1획부터). 각 글자 화면 획수 = 한국 사전 획수와 같습니다.</div>
<div class="grid">{''.join(cells)}</div>'''


async def main():
    SHOTS.mkdir(parents=True, exist_ok=True)
    KR = load_kr()
    d = KR['d']
    data = {}
    res = {}
    DD = load_D()['d']
    for c in CHARS:
        ent = d.get(c)
        if not ent and c in DD:          # 御 — 한국·중국 자형이 같은 글자는 cn 자료 1벌을 쓴다
            ent = DD[c]
        if not ent:
            res[c] = {'ok': False, 'why': '자료 없음'}
            continue
        S = ent[0]; M = ent[1]
        data[c] = (S, M)
        nv = nav.load_char(c)
        nvm = [it['pts'] for it in nv]
        asg, cost = nav.assign(nvm, M)
        ident = (len(M) == len(nvm)) and asg == list(range(len(asg)))
        pairs = [cost[i][j] for i, j in enumerate(asg) if j >= 0]
        res[c] = {'n': len(S), 'expect': EXPECT[c], 'countOk': len(S) == EXPECT[c],
                  'refN': len(nvm), 'orderOk': ident,
                  'costMean': round(sum(pairs) / max(len(pairs), 1), 3),
                  'costMax': round(max(pairs), 3) if pairs else None}
        p = SHOTS / f'step-{c}.png'
        await sheet.shot(c, S, M, str(p))
        print('sheetd', p)

    # 모음 시트
    from playwright.async_api import async_playwright
    ov = HERE / 'logs' / 'overview.html'
    ov.parent.mkdir(exist_ok=True)
    ov.write_text(overview_html(data), encoding='utf-8')
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 1160, 'height': 900})
        await pg.goto('file://' + str(ov))
        await pg.wait_for_timeout(250)
        el = await pg.query_selector('body')
        await el.screenshot(path=str(SHOTS / 'sheet-00-overview.png'))
        await b.close()
    print('overview done')

    (HERE / 'results-sheets.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
    bad = [c for c in CHARS if not (res.get(c, {}).get('countOk') and res.get(c, {}).get('orderOk'))]
    print('count/order 실패:', bad)
    print(json.dumps(res, ensure_ascii=False))

asyncio.run(main())
