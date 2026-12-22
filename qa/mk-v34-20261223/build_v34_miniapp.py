# -*- coding: utf-8 -*-
"""v32 피클 미니앱용 HTML 빌드: 공개 v32 index.html + 🧪 테스트 리모컨(core·adapter) — v31과 같은 삽입 방식.

core: work/backup/20261221-mk-v30-pre/remote-core-block.txt
adapter: work/tmp/remote_adapter.txt
anchor: 본문 스크립트 끝 `if(TOTAL_Q < 1){...}\n\n\n})();` 안에 adapter 삽입, </head> 앞에 core 삽입
"""
import hashlib, os, shutil, sys

PUB = '/workspace/work/happystudy/middle-korean/index.html'
OUT_DIR = '/workspace/work/backup/20261223-mk-v34-miniapp'
CORE = '/workspace/work/backup/20261221-mk-v30-pre/remote-core-block.txt'
ADP = '/workspace/work/tmp/remote_adapter.txt'


def compose(idx, core, adp):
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
    return cand


def hash_from(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()

def main():
    core = open(CORE, encoding='utf-8').read()
    adp = open(ADP, encoding='utf-8').read()
    if '--verify-v33' in sys.argv:
        v33 = open('/workspace/work/backup/20261223-middle-korean-v34/index.html', encoding='utf-8').read()
        got = compose(v33, core, adp)
        h = hashlib.sha256(got.encode('utf-8')).hexdigest()
        prev = hash_from('/workspace/work/backup/20261223-mk-v33-miniapp/miniapp-index.html')
        print('v33 reconstruction:', len(got.encode('utf-8')), h, 'MATCH' if h == prev else 'MISMATCH prev=' + prev)
        assert h == prev
    idx = open(PUB, encoding='utf-8').read()
    cand = compose(idx, core, adp)
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, 'miniapp-index.html')
    open(out, 'w', encoding='utf-8').write(cand)
    shutil.copy('/workspace/work/happystudy/middle-korean/munji-library.webp', os.path.join(OUT_DIR, 'munji-library.webp'))
    shutil.copy('/workspace/work/happystudy/middle-korean/sw.js', os.path.join(OUT_DIR, 'sw.js'))
    print('miniapp built:', out, len(cand.encode('utf-8')), hashlib.sha256(cand.encode('utf-8')).hexdigest())


if __name__ == '__main__':
    main()
