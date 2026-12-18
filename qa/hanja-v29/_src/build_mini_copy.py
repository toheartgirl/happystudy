# -*- coding: utf-8 -*-
"""미니앱 사본 만들기 — PWA(hanja-chinese) 파일을 피클 미니앱용 사본으로 옮긴다.
   · index.html: PWA 파일 + 🧪 테스트 리모컨 core(</style> 뒤) + adapter(맨 끝)
   · 나머지 데이터 파일은 그대로 복사 (sw.js 는 미니앱에 넣지 않는다)

usage: python3 build_mini_copy.py
"""
import pathlib, re, shutil, sys

PWA = pathlib.Path('/workspace/work/happystudy/hanja-chinese')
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

    # core 는 </style> 바로 뒤(= <body> 앞)에 넣는다
    anchor = '</style>\n'
    k = pwa.index(anchor) + len(anchor)
    new = pwa[:k] + core + '\n' + pwa[k:]
    new = new.rstrip() + '\n' + adapter
    (MINI / 'index.html').write_text(new, encoding='utf-8')

    for name in ['data-hanja.js', 'data-strokes.js', 'data-strokes-kr.js', 'data-stroke-info.js',
                 'data-official.js', 'data-yakja.js', 'data-hsk.js', 'data-exam.js', 'data-rest.js',
                 'data-audio-zh.js', 'ARPHICPL.js', 'ARPHICPL.TXT', 'manifest.webmanifest']:
        src = PWA / name
        if src.exists():
            shutil.copy2(src, MINI / name)
    # v29: 중국어 발음 스프라이트 MP3 2개(각 3.8MB · 미니앱 파일당 5MB 제한)를 미니앱 폴더에 넣는다
    (MINI / 'assets').mkdir(exist_ok=True)
    old_mp3 = MINI / 'assets' / 'zh-sprite.mp3'
    if old_mp3.exists():
        old_mp3.unlink()
    for nm in ['zh-sprite-1.mp3', 'zh-sprite-2.mp3']:
        shutil.copy2(PWA / 'assets' / nm, MINI / 'assets' / nm)
    print('mini copy rebuilt:', MINI / 'index.html', len(new), 'bytes')


if __name__ == '__main__':
    main()
