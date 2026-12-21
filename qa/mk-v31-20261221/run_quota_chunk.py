#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R28-05/06 할당량 검사(quota)를 경우별 묶음으로 나눠 실행하는 도우미.
사용: MK_URL=... MK_TAG=live MK_OUT=results-live-v31new-quota-a.json python3 run_quota_chunk.py manual:0:0 manual:95:0 manual:6000:0
"""
import sys, os, json, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_v31_new as T
from browser_helper import sync_playwright, launch

ROOT = Path('/workspace/work/happystudy/qa/mk-v31-20261221')


def main():
    specs = sys.argv[1:]
    T.start_local_server()
    with sync_playwright() as pw:
        b, ctx0, pg0 = launch(pw)
        T.CUR['group'] = 'R28-05/06'
        for spec in specs:
            mode, margin, two = spec.split(':')
            try:
                if mode == 'autotwo':
                    T.auto_twotab_case(b, int(margin))
                else:
                    T.quota_case(b, mode, int(margin), two_tab=(two == '1'))
            except Exception as e:
                import traceback; traceback.print_exc()
                T.chk('%s crashed' % spec, False, str(e)[:200])
        b.close()
    out = ROOT / os.environ.get('MK_OUT', 'results-%s-v31new-quota.json' % os.environ.get('MK_TAG', 'local'))
    out.write_text(json.dumps(T.RESULTS, ensure_ascii=False, indent=1), encoding='utf-8')
    passed = sum(1 for r in T.RESULTS if r['ok'])
    print('\nTOTAL %d/%d passed' % (passed, len(T.RESULTS)), flush=True)


if __name__ == '__main__':
    main()
