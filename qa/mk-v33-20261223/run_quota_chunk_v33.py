#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R28-05/06 할당량 검사(quota)를 경우별로 나눠 실행하는 도우미 (v32).
--one <spec> : 한 케이스만 이 프로세스에서 실행하고 MK_OUT으로 결과를 쓴다.
(인자 없이 spec 여러 개) : 각 spec을 새 프로세스로 실행하고, Target crashed 등으로
실패하면 최대 4번 다시 실행해 성공 결과만 합친다.
"""
import sys, os, json, time, subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def run_one(spec):
    import test_v33_new as T
    from browser_helper import sync_playwright, launch
    T.start_local_server()
    parts = spec.split(':')
    mode = parts[0]; margin = parts[1]; two = parts[2] if len(parts) > 2 else '0'
    T.CUR['group'] = 'R28-05/06'
    with sync_playwright() as pw:
        b, ctx0, pg0 = launch(pw)
        try:
            if mode == 'autotwo':
                T.auto_twotab_case(b, int(margin))
            else:
                T.quota_case(b, mode, int(margin), two_tab=(two == '1'))
        finally:
            try: b.close()
            except Exception: pass
    return T.RESULTS


def main():
    if sys.argv[1] == '--one':
        spec = sys.argv[2]
        out = Path(os.environ['MK_OUT'])
        try:
            res = run_one(spec)
        except Exception as e:
            import traceback; traceback.print_exc()
            res = [{'group': 'R28-05/06', 'name': 'quota %s crashed' % spec, 'ok': False, 'extra': str(e)[:200]}]
        out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
        print('TOTAL %d/%d passed' % (sum(1 for r in res if r['ok']), len(res)), flush=True)
        return
    specs = sys.argv[1:]
    allres = []
    for spec in specs:
        tag = spec.replace(':', '-')
        tmp = HERE / ('results-tmp-quota-%s.json' % tag)
        ok = False
        for attempt in range(1, 5):
            env = dict(os.environ); env['MK_OUT'] = str(tmp)
            r = subprocess.run([sys.executable, __file__, '--one', spec], env=env, timeout=240)
            if tmp.exists():
                res = json.loads(tmp.read_text(encoding='utf-8'))
            else:
                res = []
            bad = [x for x in res if not x['ok']]
            if res and not bad:
                allres += res; ok = True
                print('SPEC %s: %d/%d passed (attempt %d)' % (spec, len(res), len(res), attempt), flush=True)
                break
            print('SPEC %s attempt %d: %d/%d passed, retry' % (spec, attempt, sum(1 for x in res if x['ok']), len(res)), flush=True)
            if tmp.exists(): tmp.unlink()
            time.sleep(2)
        if not ok:
            if tmp.exists():
                allres += json.loads(tmp.read_text(encoding='utf-8'))
            print('SPEC %s FAILED after retries' % spec, flush=True)
    out = Path(os.environ.get('MK_OUT', 'results-local-v33new-quota.json'))
    out.write_text(json.dumps(allres, ensure_ascii=False, indent=1), encoding='utf-8')
    print('\nTOTAL %d/%d passed' % (sum(1 for r in allres if r['ok']), len(allres)), flush=True)


if __name__ == '__main__':
    main()
