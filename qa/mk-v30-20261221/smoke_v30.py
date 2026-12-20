# -*- coding: utf-8 -*-
"""v30 로컬 스모크: 데이터 적재·카운트·허브 4탭·신규 문항 흐름·콘솔 오류."""
import json, os, subprocess, sys, time, threading, http.server, socketserver, functools
from browser_helper import launch, ARGS_SINGLE

ROOT = '/workspace/work'
PORT = 8895

class _Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

def serve():
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    httpd = _Srv(('127.0.0.1', 0), h)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd

def main():
    httpd = serve()
    PORT = httpd.server_address[1]
    from playwright.sync_api import sync_playwright
    out = {'ok': True, 'errs': []}
    with sync_playwright() as pw:
        b, ctx, pg = launch(pw, ARGS_SINGLE)
        logs = []
        pg.on('console', lambda m: logs.append((m.type, m.text)) if m.type in ('error', 'warning') else None)
        pg.on('pageerror', lambda e: logs.append(('pageerror', str(e))))
        pg.goto('http://127.0.0.1:%d/happystudy/middle-korean/' % PORT, wait_until='load')
        pg.wait_for_timeout(1200)
        data = pg.evaluate("""() => ({
            total: AREAS.reduce((n,a)=>n+a.groups.reduce((m,g)=>m+g.questions.length,0),0), areas: AREAS.map(a => [a.id, a.name, a.groups.length, a.groups.reduce((n,g)=>n+g.questions.length,0)]),
            gloss: GLOSSARY.length, study: STUDY.length,
            cats: Array.from(new Set(GLOSSARY.map(g => g.cat))),
            newQ: AREAS.find(a=>a.id==='vocab').groups.slice(-4).map(g => [g.subject, g.questions.length, g.questions[0].id]),
            litF: AREAS.find(a=>a.id==='literature').groups.filter(g=>g.passage && g.passage.further).length,
            litMissing: AREAS.find(a=>a.id==='literature').groups.map((g,i)=>[i, g.passage && g.passage.further ? 1 : 0]).filter(x=>x[1]===0).map(x=>x[0]),
            rd4: AREAS.find(a=>a.id==='reading').groups.filter(g=>g.passage.further.points.length===4).length,
            rdN: AREAS.find(a=>a.id==='reading').groups.length,
            tabs: Array.from(document.querySelectorAll('#hubTabs button')).map(b=>b.textContent),
            tsMeta: document.getElementById('tsMeta').textContent,
            areaCount: document.getElementById('areaCount').textContent,
            hubMeta: document.getElementById('hubMeta').textContent,
            solved: document.getElementById('statSolved').textContent,
            sw: navigator.serviceWorker ? 1 : 0
        })""")
        out['data'] = data
        # enter app (title screen) - find button
        if pg.evaluate("document.body.classList.contains('ts-on')"):
            pg.evaluate("document.getElementById('tsStart').click()"); pg.wait_for_timeout(400)
        # hub view via home tile
        pg.evaluate("""() => { var h=document.getElementById('hubCard'); if(h) h.click(); }""")
        pg.wait_for_timeout(400)
        # click vocab tab
        pg.click('#hubTabs button[data-cat="vocab"]')
        pg.wait_for_timeout(400)
        out['vocabTab'] = pg.evaluate("""() => ({cards: document.querySelectorAll('#hubBody .scard').length, terms: document.querySelectorAll('#hubBody .gl-item').length, lead: (document.querySelector('#hubBody .hub-lead')||{}).textContent||'', bodyLen: document.getElementById('hubBody').innerText.length})""")
        # click first check option
        chk = pg.evaluate("""() => { var b=document.querySelector('#hubBody .chk-opt'); if(!b) return null; b.click(); var fb=b.closest('.chk').querySelector('.chk-fb'); return fb ? fb.textContent : null; }""")
        out['checkFb'] = chk
        # term sheet
        pg.evaluate("""() => { var t=document.querySelector('#hubBody .gl-item'); if(t) t.click(); }""")
        pg.wait_for_timeout(200)
        out['termSheet'] = pg.evaluate("""() => ({hidden: document.getElementById('termSheet').hidden, term: document.getElementById('sheetTerm').textContent, cat: document.getElementById('sheetCat').textContent})""")
        pg.evaluate("""() => { var c=document.getElementById('sheetClose'); if(c) c.click(); }""")
        # overflow check at 390
        out['overflow390'] = pg.evaluate("""() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})""")
        out['logs'] = logs
        b.close()
    httpd.shutdown()
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
