#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v51 회귀 스위트 러너 — 샌드박스 스레드 한도(Target crashed / can't start new thread) 플레이크 시 재시도.

usage: python3 run_regress.py script1.py script2.py ...
각 스크립트의 stdout/stderr 는 run-<name>.log 에 남기고, '==== ... PASS ====' 줄이 나오면 성공으로 본다.
"""
import subprocess, sys, time, pathlib

HERE = pathlib.Path('/workspace/work/happystudy/qa/chess-v51-20261223')
env_lines = ['LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu']
import os
env = os.environ.copy(); env['LD_LIBRARY_PATH'] = env_lines[0].split('=', 1)[1]

for script in sys.argv[1:]:
    log = HERE / ('run-%s.log' % script)
    ok = False
    for attempt in range(1, 5):
        with open(log, 'w') as f:
            p = subprocess.run([sys.executable, '-u', str(HERE / script)], stdout=f, stderr=subprocess.STDOUT,
                               cwd=str(HERE), env=env, timeout=240)
        txt = log.read_text(encoding='utf-8', errors='replace')
        summ = [l for l in txt.split('\n') if l.startswith('==== ')]
        if summ:
            print('%-34s try%d -> %s' % (script, attempt, summ[-1]))
            for l in txt.split('\n'):
                if l.startswith('FAIL '):
                    print('   ', l[:200])
            ok = True
            break
        tail = txt.strip().split('\n')[-1] if txt.strip() else '(empty)'
        print('%-34s try%d FAIL-RETRY: %s' % (script, attempt, tail[:100]))
        time.sleep(4)
    if not ok:
        print('%-34s GAVE UP' % script)
