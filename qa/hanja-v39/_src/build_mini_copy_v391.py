#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""미니앱 사본 만들기 (v39.1) — PWA(hanja-chinese) 파일을 피클 미니앱용 사본으로 옮긴다.
   · index.html: PWA 파일 + 🧪 테스트 리모컨 core(</style> 뒤) + adapter(맨 끝)
   · 나머지 데이터 파일·글꼴·중국어 음성 조각 24개는 그대로 복사 (sw.js 는 미니앱에 넣지 않는다)
   · v39.1: PWA index.html(v39.1) + data-deep.js(R39-01·02 교정본) 포함 복사 · 🧪 테스트 리모컨 core/adapter는 기존 사본에서 그대로 보존

usage: python3 qa/hanja-v39/_src/build_mini_copy_v391.py
"""
import pathlib, shutil

PWA = pathlib.Path(__file__).resolve().parents[3] / 'hanja-chinese'   # 이 저장소 사본의 hanja-chinese
MINI = pathlib.Path('/workspace/mini-apps/hanja-chinese')

CORE_MARK = '<!--hj-test-remote-core-->'
ADAPTER_MARK = '<!-- ══════════ 🧪 테스트 리모컨 (피클 미니앱 전용) ══════════ -->'


def extract_blocks(mini_html):
    i = mini_html.index(CORE_MARK)
    j = mini_html.index('</script>', i) + len('</script>')
    core = mini_html[i:j]
    a = mini_html.index(ADAPTER_MARK)
    adapter = mini_html[a:]
    return core, adapter


def main():
    old = (MINI / 'index.html').read_text(encoding='utf-8')
    core, adapter = extract_blocks(old)
    pwa = (PWA / 'index.html').read_text(encoding='utf-8')
    assert CORE_MARK in old and ADAPTER_MARK in old

    anchor = '</style>\n'
    k = pwa.index(anchor) + len(anchor)
    new = pwa[:k] + core + '\n' + pwa[k:]
    new = new.rstrip() + '\n' + adapter
    (MINI / 'index.html').write_text(new, encoding='utf-8')

    for name in ['data-hanja.js', 'data-strokes.js', 'data-strokes-kr.js', 'data-stroke-info.js',
                 'data-official.js', 'data-yakja.js', 'data-hsk.js', 'data-exam.js', 'data-rest.js', 'data-deep.js',
                 'data-audio-zh.js', 'ARPHICPL.js', 'ARPHICPL.TXT', 'manifest.webmanifest']:
        src = PWA / name
        if src.exists():
            shutil.copy2(src, MINI / name)

    # v29 스프라이트 정리 → v30 조각 24개
    (MINI / 'assets').mkdir(exist_ok=True)
    for nm in ['zh-sprite-1.mp3', 'zh-sprite-2.mp3', 'zh-sprite.mp3']:
        p = MINI / 'assets' / nm
        if p.exists():
            p.unlink()
    for i in range(1, 25):
        nm = 'zh-chunk-%02d.mp3' % i
        shutil.copy2(PWA / 'assets' / nm, MINI / 'assets' / nm)

    # v30: 간체·중국어 글자 서브셋 글꼴
    (MINI / 'fonts').mkdir(exist_ok=True)
    shutil.copy2(PWA / 'fonts' / 'hanja-zh.woff2', MINI / 'fonts' / 'hanja-zh.woff2')
    shutil.copy2(PWA / 'fonts' / 'hanja-zh.woff', MINI / 'fonts' / 'hanja-zh.woff')
    # 피클 미니앱은 .woff2 파일을 올리지 않는다 → 미니앱 사본은 .woff만 가리키게 바꾼다
    old_ff = "src:url('fonts/hanja-zh.woff2') format('woff2'),url('fonts/hanja-zh.woff') format('woff')"
    assert new.count(old_ff) == 1, 'HanjaZh @font-face'
    mm = (MINI / 'index.html').read_text(encoding='utf-8')
    assert mm.count(old_ff) == 1
    (MINI / 'index.html').write_text(mm.replace(old_ff, "src:url('fonts/hanja-zh.woff') format('woff')"), encoding='utf-8')
    print('mini copy rebuilt:', MINI / 'index.html', len(new), 'bytes')


if __name__ == '__main__':
    main()
