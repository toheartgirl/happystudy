#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v42 R41-01 — 피클 미니앱(api) 백엔드 app.py 의 친구 대전 시계 스냅샷(clk) 단위 검증.

방 생성 → 참가 → 착수마다 서버가 {tm, w, b, t0, ply} 를 확정하는지, 시간 패(서버 시각 기준) 확정,
재대국 초기화, 제한시간 없음(숨김)까지 Flask test_client 로 확인한다.
"""
import json, os, sys, tempfile, time, pathlib

TMP = tempfile.mkdtemp(prefix='catchess-v42-api-')
os.environ['DATA_DIR'] = TMP
sys.path.insert(0, '/workspace/mini-apps/cat-chess')
import app as appmod   # noqa: E402

RES = []


def chk(name, cond, extra=''):
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:400]})
    print(('PASS ' if cond else 'FAIL ') + name + ('   ' + str(extra)[:240] if extra != '' else ''))


def calls(client, who):
    return {'X-User': who}


def post(client, who, path, body):
    r = client.post(path, json=body, headers=calls(client, who))
    return r.status_code, r.get_json()


def get(client, who, path):
    r = client.get(path, headers=calls(client, who))
    return r.status_code, r.get_json()


def main():
    appmod.app.config['TESTING'] = True
    c = appmod.app.test_client()
    st, j = post(c, 'host', '/api/room/create', {'hostSide': 'w', 'wBreed': 'dust', 'bBreed': 'calico', 'timer': '3'})
    code = j['code']
    chk('A1 방 생성 timer 3 · clk 없음(대기 중)', st == 200 and j['ok'] and j['room']['timer'] == '3' and j['room'].get('clk') is None and j['room'].get('t0') is None, j['room'].get('clk'))
    st, j = post(c, 'guest', '/api/room/join', {'code': code})
    clk = j['room']['clk']
    chk('A2 참가: clk={tm 3, w 180, b 180, ply 0, t0(ms)} · t0 양수 13자리',
        st == 200 and clk['tm'] == '3' and clk['w'] == 180 and clk['b'] == 180 and clk['ply'] == 0 and clk['t0'] == j['room']['t0'] and clk['t0'] > 1600000000000, clk)
    st, j = post(c, 'host', '/api/room/move', {'code': code, 'from': 52, 'to': 36, 'promo': None, 'ply': 0})
    clk1 = j['room']['clk']
    chk('A3 백 e2e4(ply 0): 서버가 새 스냅샷 확정 — ply 1 · w 만 감소 · b 180 그대로 · t0 증가',
        st == 200 and clk1['ply'] == 1 and clk1['w'] < 180 and clk1['w'] > 175 and clk1['b'] == 180 and clk1['t0'] >= clk['t0'], clk1)
    time.sleep(0.4)
    st, j = post(c, 'guest', '/api/room/move', {'code': code, 'from': 12, 'to': 28, 'promo': None, 'ply': 1})
    clk2 = j['room']['clk']
    chk('A4 흑 e7e5(ply 1): ply 2 · b 만 감소(약 0.4초) · w 는 clk1 그대로',
        st == 200 and clk2['ply'] == 2 and clk2['b'] < 180 and clk2['b'] > 178.5 and clk2['w'] == clk1['w'] and clk2['t0'] > clk1['t0'], clk2)
    chk('A5 public 에 기존 timer·t0 도 유지(하위 호환)', j['room']['timer'] == '3' and j['room']['t0'] > 0, (j['room']['timer'], j['room']['t0']))

    # 손님·방장 양쪽이 같은 clk 를 본다
    st, jh = get(c, 'host', '/api/room/' + code)
    st, jg = get(c, 'guest', '/api/room/' + code)
    chk('A6 폴링: 방장·손님 응답의 clk 가 같음', jh['room']['clk'] == jg['room']['clk'] == clk2, (jh['room']['clk'], jg['room']['clk']))
    chk('A7 응답 side: 방장 w · 손님 b', jh['room']['side'] == 'w' and jg['room']['side'] == 'b', (jh['room']['side'], jg['room']['side']))

    # 시간패 — 서버 저장값을 과거로 옮겨 백 시간 소진
    room = appmod.load_room(code)
    room['clk'] = {'tm': '3', 'w': 0.5, 'b': 170, 't0': int(time.time() * 1000) - 3000, 'ply': 2}
    appmod.save_room(room)
    st, j = get(c, 'guest', '/api/room/' + code)
    chk('A8 서버 시각 기준 백 시간 소진 → status over · result timeout · winner b',
        st == 200 and j['room']['status'] == 'over' and j['room']['result'] == {'kind': 'timeout', 'winner': 'b'}, j['room'].get('result'))
    st, jh2 = get(c, 'host', '/api/room/' + code)
    chk('A9 시간패 확정은 방장 응답에서도 동일(status over · winner b)', jh2['room']['status'] == 'over' and jh2['room']['result']['winner'] == 'b', jh2['room'].get('result'))

    # 재대국 — 선후공 교체 · clk 초기화 · 5분
    st, j = post(c, 'host', '/api/room/rematch', {'code': code, 'timer': '5'})
    clkr = j['room']['clk']
    chk('A10 재대국: hostSide b · timer 5 · clk {w 300, b 300, ply 0, t0 새 값}',
        st == 200 and j['room']['hostSide'] == 'b' and j['room']['timer'] == '5' and clkr['tm'] == '5' and clkr['w'] == 300 and clkr['b'] == 300 and clkr['ply'] == 0 and clkr['t0'] > clk2['t0'], clkr)
    st, j = post(c, 'guest', '/api/room/move', {'code': code, 'from': 52, 'to': 36, 'promo': None, 'ply': 0})
    chkr = j['room']['clk']
    chk('A11 재대국 뒤 흰(손님) 첫 수: clk.ply 1 · w 감소 · b 300', st == 200 and chkr['ply'] == 1 and chkr['w'] < 300 and chkr['b'] == 300, chkr)

    # 제한시간 없음
    st, j = post(c, 'host', '/api/room/create', {'hostSide': 'w', 'wBreed': 'dust', 'bBreed': 'calico', 'timer': 'none'})
    code2 = j['code']
    post(c, 'guest', '/api/room/join', {'code': code2})
    st, j = get(c, 'guest', '/api/room/' + code2)
    clkn = j['room']['clk']
    chk('A12 제한시간 없음: clk tm none · w/b 0 · 서버 시간패 없음', clkn['tm'] == 'none' and clkn['w'] == 0 and clkn['b'] == 0 and j['room']['status'] == 'playing', clkn)
    st, j = post(c, 'host', '/api/room/move', {'code': code2, 'from': 52, 'to': 36, 'promo': None, 'ply': 0})
    chk('A13 제한시간 없음 착수: clk tm none 유지(0)', st == 200 and j['room']['clk']['tm'] == 'none' and j['room']['clk']['w'] == 0, j['room'].get('clk'))

    ok = sum(1 for r in RES if r['ok'])
    print('\n==== api-clock: %d/%d PASS ====' % (ok, len(RES)))
    out = pathlib.Path('/workspace/work/happystudy/qa/chess-v51-20261223/results-api-clock.json')
    json.dump(RES, open(out, 'w'), ensure_ascii=False, indent=1)
    return 0 if ok == len(RES) else 1


if __name__ == '__main__':
    sys.exit(main())
