# -*- coding: utf-8 -*-
"""v31 피클 미니앱용 HTML 빌드: 공개 v31 index.html + 🧪 테스트 리모컨(core·adapter) — v30과 같은 삽입 방식.

core: work/test-remote/core.html (work/backup/20261221-mk-v30-pre/remote-core-block.txt 와 동일)
adapter: work/tmp/remote_adapter.txt
anchor: 본문 스크립트 끝 `if(TOTAL_Q < 1){...}\n\n\n})();` 안에 adapter 삽입, </head> 앞에 core 삽입
"""
import hashlib, os

PUB = '/workspace/work/happystudy/middle-korean/index.html'
OUT_DIR = '/workspace/work/backup/20261221-mk-v31-miniapp'
CORE = '/workspace/work/backup/20261221-mk-v30-pre/remote-core-block.txt'   # <!--hj-test-remote-core--> + core.html
ADP = '/workspace/work/tmp/remote_adapter.txt'                             # /*hj-test-remote-adapter*/ 로 시작


def main():
    idx = open(PUB, encoding='utf-8').read()
    core = open(CORE, encoding='utf-8').read()
    adp = open(ADP, encoding='utf-8').read()
    assert core.startswith('<!--hj-test-remote-core-->')
    assert adp.startswith('/*hj-test-remote-adapter*/')
    assert 'hj-test-remote' not in idx and '__hjTestRemote' not in idx
    mark = '<!--hj-test-remote-core-->'
    corebody = core[len(mark):].lstrip('\n')
    anchor = '  if(TOTAL_Q < 1){ /* 문항이 없으면 아무것도 하지 않는다 */ }\n\n\n})();'
    assert idx.count(anchor) == 1 and idx.count('</head>') == 1
    cand = idx.replace('</head>', mark + '\n' + corebody.rstrip('\n') + '\n</head>', 1)
    cand = cand.replace(anchor, '  if(TOTAL_Q < 1){ /* 문항이 없으면 아무것도 하지 않는다 */ }\n' + adp + '\n\n\n})();', 1)
    assert cand.count('<!--hj-test-remote-core-->') == 1 and cand.count('/*hj-test-remote-adapter*/') == 1
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, 'miniapp-index.html')
    open(out, 'w', encoding='utf-8').write(cand)
    # 폴더 동반 파일(웹폰트·SW) — 공개 v31 폴더에서 복사
    import shutil
    shutil.copy('/workspace/work/happystudy/middle-korean/munji-library.webp', os.path.join(OUT_DIR, 'munji-library.webp'))
    shutil.copy('/workspace/work/happystudy/middle-korean/sw.js', os.path.join(OUT_DIR, 'sw.js'))
    print('miniapp built:', out, len(cand.encode('utf-8')), hashlib.sha256(cand.encode('utf-8')).hexdigest())


if __name__ == '__main__':
    main()
