# -*- coding: utf-8 -*-
"""자원이 빡빡한 실행 환경에서 Chromium 생성을 재시도하는 도우미."""
import time
from playwright.sync_api import sync_playwright  # noqa

ARGS_SINGLE = ['--single-process', '--no-zygote', '--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage',
               '--disable-threaded-compositing', '--disable-threaded-animation', '--js-flags=--single-threaded',
               '--disable-background-networking', '--disable-component-update', '--disable-sync', '--no-first-run',
               '--disable-extensions', '--mute-audio', '--disable-breakpad']
ARGS_MULTI = ['--no-sandbox', '--no-zygote', '--disable-gpu', '--disable-dev-shm-usage', '--renderer-process-limit=1',
              '--disable-threaded-animation',
              '--disable-background-networking', '--disable-component-update', '--disable-sync', '--no-first-run',
              '--disable-extensions', '--mute-audio', '--disable-breakpad']


def launch(pw, args=None, tries=12, wait=3):
    args = args or ARGS_MULTI
    last = None
    for i in range(tries):
        b = None
        try:
            b = pw.chromium.launch(args=args)
            ctx = b.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR', timezone_id='Asia/Seoul')
            pg = ctx.new_page()
            pg.goto('about:blank')
            return b, ctx, pg
        except Exception as e:  # Target crashed 등
            last = e
            try:
                if b:
                    b.close()
            except Exception:
                pass
            time.sleep(wait)
    raise last
