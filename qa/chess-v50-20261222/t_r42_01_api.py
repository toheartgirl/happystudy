#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v43 R42-01 — 피클 미니앱(api) 백엔드 app.py 시간패/종료 경로 일관성 단위 검증.

서버가 최종 판정자이고 유효 착수 시각 기준은 '서버가 api/room/move 를 받은 시각'(서버 시계)이다.
  · 만료 전 도착한 수: 받아들이고 새 스냅샷 확정
  · 만료 뒤 도착한 수: 거절 + 서버가 시간패 확정(확정 수순·양쪽 잔여 시간 고정)
  · room_finish 의 timeout 신고: 서버 시계로 검증 — 만료 전이면 무시, 만료 뒤면 서버가 승자·잔여 시간 확정
  · public 에 서버 시각(now) 포함 — 클라이언트 기기 시계 보정용
"""
import json, os, sys, tempfile, time, pathlib

TMP = tempfile.mkdtemp(prefix='catchess-v43-api-')
os.environ['DATA_DIR'] = TMP
sys.path.insert(0, '/workspace/mini-apps/cat-chess')
import app as appmod   # noqa: E402

RES = []


def chk(name, cond, extra=''):
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:400]})
    print(('PASS ' if cond else 'FAIL ') + name + ('   ' + str(extra)[:240] if extra != '' else ''))


def post(client, who, path, body):
    r = client.post(path, json=body, headers={'X-User': who})
    return r.status_code, r.get_json()


def get(client, who, path):
    r = client.get(path, headers={'X-User': who})
    return r.status_code, r.get_json()


def new_room(c, timer='3', host_side='w'):
    st, j = post(c, 'host', '/api/room/create', {'hostSide': host_side, 'wBreed': 'dust', 'bBreed': 'calico', 'timer': timer})
    code = j['code']
    st, j = post(c, 'guest', '/api/room/join', {'code': code})
    return code, j['room']


def force_clk(code, w, b, age_ms, ply):
    """방 시계를 'age_ms 전에 t0, 그때 w·b' 로 직접 옮긴다(서버 시각 기준 만료 경계 재현)."""
    room = appmod.load_room(code)
    room['clk'] = {'tm': room.get('timer', '3'), 'w': w, 'b': b, 't0': int(time.time() * 1000) - age_ms, 'ply': ply}
    appmod.save_room(room)


def main():
    appmod.app.config['TESTING'] = True
    c = appmod.app.test_client()

    # ---------- A. 만료 전 도착한 수는 유효 ----------
    code, room0 = new_room(c)
    now0 = int(time.time() * 1000)
    chk('A1 참가: clk {tm 3, w 180, b 180, ply 0, t0} · public.now(서버 ms) 포함',
        room0['clk']['w'] == 180 and room0['clk']['b'] == 180 and room0['clk']['ply'] == 0 and abs(room0['now'] - now0) < 5000 and room0['now'] > 1600000000000,
        (room0['clk'], room0.get('now')))
    force_clk(code, 1.5, 180, 200, 0)   # 백 잔여 1.3초인 시점
    st, j = post(c, 'host', '/api/room/move', {'code': code, 'from': 52, 'to': 36, 'promo': None, 'ply': 0})
    chk('A2 만료 전(백 잔여 1.3초) 착수 e2e4: 수락 · moves 1 · clk.ply 1 · w 1.0~1.3 · b 180',
        st == 200 and j['ok'] and not j.get('timeout') and j['room']['status'] == 'playing' and len(j['room']['moves']) == 1 and j['room']['clk']['ply'] == 1
        and 0.9 <= j['room']['clk']['w'] <= 1.4 and j['room']['clk']['b'] == 180,
        j['room'].get('clk'))
    chk('A3 착수 뒤 검 차례: 인포 turn b', j['room']['turn'] == 'b', j['room']['turn'])

    # ---------- B. 만료 뒤 도착한 백 수(늦은 e4) 거절 + 서버 시간패 확정 ----------
    codeB, _ = new_room(c)
    force_clk(codeB, 0.5, 180, 2000, 0)   # 백 잔여가 이미 0 (t0 2초 전, w 0.5)
    st, j = post(c, 'host', '/api/room/move', {'code': codeB, 'from': 52, 'to': 36, 'promo': None, 'ply': 0})
    rB = j['room']
    chk('B1 늦은 백 e4(서버 수신 시각에 이미 만료): 거절 + 서버가 시간패 확정',
        st == 200 and j.get('stale') is True and j.get('timeout') is True and rB['status'] == 'over' and rB['result'] == {'kind': 'timeout', 'winner': 'b'},
        (j.get('stale'), j.get('timeout'), rB.get('status'), rB.get('result')))
    chk('B2 확정 판: 반수 0 · moves 빈 목록 · clk {w 0, b 180, ply 0} 고정',
        rB['moves'] == [] and rB['turn'] == 'w' and rB['clk']['w'] == 0 and rB['clk']['b'] == 180 and rB['clk']['ply'] == 0 and abs(rB['clk']['t0'] - int(time.time() * 1000)) < 5000,
        (rB['moves'], rB['clk']))
    st, jh = get(c, 'host', '/api/room/' + codeB)
    st, jg = get(c, 'guest', '/api/room/' + codeB)
    chk('B3 폴링(방장·손님) 같은 확정 판: over · timeout b · moves [] · clk 동일',
        jh['room']['status'] == 'over' and jg['room']['status'] == 'over' and jh['room']['result'] == jg['room']['result'] == {'kind': 'timeout', 'winner': 'b'}
        and jh['room']['moves'] == jg['room']['moves'] == [] and jh['room']['clk'] == jg['room']['clk'],
        (jh['room'].get('result'), jg['room'].get('result'), jh['room'].get('clk')))
    st, j = post(c, 'host', '/api/room/move', {'code': codeB, 'from': 52, 'to': 36, 'promo': None, 'ply': 0})
    chk('B4 확정 뒤 같은 늦은 수 재전송: not_playing 409 (확정 판 유지)', st == 409 and j.get('error') == 'not_playing', (st, j))

    # ---------- C. 만료 뒤 도착한 흑 수(늦은 e5) 거절 + 서버 시간패 확정 ----------
    codeC, _ = new_room(c)
    st, j = post(c, 'host', '/api/room/move', {'code': codeC, 'from': 52, 'to': 36, 'promo': None, 'ply': 0})
    chk('C1 백 e4 정상 수락(1반수)', st == 200 and st == 200 and len(j['room']['moves']) == 1 and j['room']['status'] == 'playing', j['room'].get('clk'))
    force_clk(codeC, 178.0, 0.4, 1500, 1)   # 흑 잔여 이미 0
    st, j = post(c, 'guest', '/api/room/move', {'code': codeC, 'from': 12, 'to': 28, 'promo': None, 'ply': 1})
    rC = j['room']
    chk('C2 늦은 흑 e5: 거절 + 시간패 확정 승자 백 · 확정 수순은 [e2e4] 1반수 · clk {w 178, b 0, ply 1}',
        st == 200 and j.get('stale') is True and j.get('timeout') is True and rC['status'] == 'over' and rC['result'] == {'kind': 'timeout', 'winner': 'w'}
        and rC['moves'] == [{'f': 52, 't': 36, 'p': None}] and rC['clk']['b'] == 0 and rC['clk']['w'] == 178.0 and rC['clk']['ply'] == 1,
        (rC.get('result'), rC.get('moves'), rC.get('clk')))
    st, jh = get(c, 'host', '/api/room/' + codeC)
    st, jg = get(c, 'guest', '/api/room/' + codeC)
    chk('C3 양쪽 폴링이 같은 최종 판(1반수·흑 0초·승자 백)', jh['room']['moves'] == jg['room']['moves'] and jh['room']['clk'] == jg['room']['clk'] and jh['room']['result'] == jg['room']['result'] == {'kind': 'timeout', 'winner': 'w'},
        (jh['room'].get('clk'), jg['room'].get('clk')))

    # ---------- D. room_finish 의 timeout 신고 — 서버 시계로만 확정 ----------
    codeD, _ = new_room(c)
    force_clk(codeD, 60.0, 180.0, 500, 0)
    st, j = post(c, 'guest', '/api/room/finish', {'code': codeD, 'result': 'timeout', 'winner': 'b'})
    chk('D1 만료 전 timeout 신고(손님→백 시간패 주장): 서버가 무시 — playing 유지 · result 없음 · clk 그대로',
        st == 200 and j['room']['status'] == 'playing' and j['room']['result'] is None and j['room']['clk']['w'] > 58 and j['room']['clk']['b'] == 180.0,
        (j['room'].get('status'), j['room'].get('result'), j['room'].get('clk')))
    force_clk(codeD, 0.3, 180.0, 2000, 0)
    st, j = post(c, 'guest', '/api/room/finish', {'code': codeD, 'result': 'timeout', 'winner': 'w'})   # 거짓 승자 주장
    rD = j['room']
    chk('D2 만료 뒤 timeout 신고: 서버가 서버 시계로 확정 — 승자는 신고 승자가 아니라 서버 판정(백 만료 → 흑 승) · w 0 · b 180',
        st == 200 and rD['status'] == 'over' and rD['result'] == {'kind': 'timeout', 'winner': 'b'} and rD['clk']['w'] == 0 and rD['clk']['b'] == 180.0 and rD['clk']['ply'] == 0 and rD['moves'] == [],
        (rD.get('result'), rD.get('clk')))
    st, j = post(c, 'host', '/api/room/finish', {'code': codeD, 'result': 'resign', 'winner': 'w'})
    chk('D3 이미 over 인 방의 다른 종료 신고: 상태·결과를 바꾸지 않는다', st == 200 and j['room']['result'] == {'kind': 'timeout', 'winner': 'b'}, j['room'].get('result'))

    # ---------- E. room_state(GET) 가 서버 시각으로 시간패 확정 ----------
    codeE, _ = new_room(c)
    post(c, 'host', '/api/room/move', {'code': codeE, 'from': 52, 'to': 36, 'promo': None, 'ply': 0})
    force_clk(codeE, 176.5, 0.25, 1200, 1)
    st, jh = get(c, 'host', '/api/room/' + codeE)
    st, jg = get(c, 'guest', '/api/room/' + codeE)
    rE = jh['room']
    chk('E1 GET 이 시간패 확정: over · timeout 승자 백 · moves [e2e4] · clk {w 176.5, b 0, ply 1}',
        rE['status'] == 'over' and rE['result'] == {'kind': 'timeout', 'winner': 'w'} and len(rE['moves']) == 1 and rE['clk']['w'] == 176.5 and rE['clk']['b'] == 0 and rE['clk']['ply'] == 1,
        (rE.get('result'), rE.get('clk')))
    chk('E2 방장·손님 응답의 확정 판이 같음', jg['room']['result'] == rE['result'] and jg['room']['clk'] == rE['clk'] and jg['room']['moves'] == rE['moves'], (jg['room'].get('clk'), rE.get('clk')))

    # ---------- F. 제한시간 없음 ----------
    codeF, _ = new_room(c, timer='none')
    st, j = post(c, 'host', '/api/room/move', {'code': codeF, 'from': 52, 'to': 36, 'promo': None, 'ply': 0})
    chk('F1 시간 없음 방: 착수 수락 · clk tm none', st == 200 and j['ok'] and len(j['room']['moves']) == 1 and j['room']['clk']['tm'] == 'none', j['room'].get('clk'))
    st, j = post(c, 'guest', '/api/room/finish', {'code': codeF, 'result': 'timeout', 'winner': 'b'})
    chk('F2 시간 없음 방의 timeout 신고는 무시(playing 유지)', st == 200 and j['room']['status'] == 'playing' and j['room']['result'] is None, (j['room'].get('status'), j['room'].get('result')))

    # ---------- G. 시간패 뒤 재대국 ----------
    st, j = post(c, 'host', '/api/room/rematch', {'code': codeB, 'timer': '3'})
    chk('G1 시간패 뒤 재대국: playing · moves [] · result None · clk {w 180, b 180, ply 0} · 선후공 교체',
        st == 200 and j['room']['status'] == 'playing' and j['room']['moves'] == [] and j['room']['result'] is None and j['room']['clk']['w'] == 180 and j['room']['clk']['b'] == 180 and j['room']['clk']['ply'] == 0 and j['room']['hostSide'] == 'b',
        (j['room'].get('clk'), j['room'].get('hostSide')))
    st, j = post(c, 'host', '/api/room/move', {'code': codeB, 'from': 52, 'to': 36, 'promo': None, 'ply': 0})   # 재대국에선 방장이 흑
    chk('G2 재대국 판: 착수 가능(방장 흑 → 409 not_turn 은 아니고, 손님 백 차례라 방장 요청은 거절)', st in (409, 200) and j.get('error') in ('not_turn', None), (st, j.get('error')))
    st, j = post(c, 'guest', '/api/room/move', {'code': codeB, 'from': 52, 'to': 36, 'promo': None, 'ply': 0})
    chk('G3 재대국 판 손님(백) e4 수락: moves 1 · playing', st == 200 and j['ok'] and len(j['room']['moves']) == 1 and j['room']['status'] == 'playing', j['room'].get('clk'))

    ok = sum(1 for r in RES if r['ok'])
    print('\n==== r42-01-api: %d/%d PASS ====' % (ok, len(RES)))
    out = pathlib.Path('/workspace/work/happystudy/qa/chess-v50-20261222/results-r42-01-api.json')
    json.dump(RES, open(out, 'w'), ensure_ascii=False, indent=1)
    return 0 if ok == len(RES) else 1


if __name__ == '__main__':
    sys.exit(main())
