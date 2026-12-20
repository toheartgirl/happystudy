#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v44 R43-01(api) — 미니앱 app.py 방 판 식별자 gid·gen: 이전 판의 늦은 수·종료 신고를 새 판에 적용하지 않는다."""
import json, os, sys, tempfile, time, pathlib

TMP = tempfile.mkdtemp(prefix='catchess-v44-api-')
os.environ['DATA_DIR'] = TMP
sys.path.insert(0, '/workspace/mini-apps/cat-chess')
import app as appmod   # noqa: E402

RES = []


def chk(name, cond, extra=''):
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:400]})
    print(('PASS ' if cond else 'FAIL ') + name + ('   ' + str(extra)[:240] if extra != '' else ''))


def post(c, who, path, body):
    r = c.post(path, json=body, headers={'X-User': who})
    return r.status_code, r.get_json()


def get(c, who, path):
    r = c.get(path, headers={'X-User': who})
    return r.status_code, r.get_json()


def new_room(c, timer='3', host_side='w'):
    st, j = post(c, 'host', '/api/room/create', {'hostSide': host_side, 'wBreed': 'dust', 'bBreed': 'calico', 'timer': timer})
    code = j['code']
    st, j = post(c, 'guest', '/api/room/join', {'code': code})
    return code, j['room']


def main():
    appmod.app.config['TESTING'] = True
    c = appmod.app.test_client()

    # A. 방 생성·참가: 판 식별자 gid·gen 공유
    code, r0 = new_room(c)
    st, jh = get(c, 'host', '/api/room/' + code)
    st2, jg = get(c, 'guest', '/api/room/' + code)
    gid1 = r0.get('gid')
    chk('A1 방 생성·참가: public 에 gid(비어 있지 않음)·gen 1 포함 · 방장·손님 같은 gid',
        bool(gid1) and r0.get('gen') == 1 and jh['room']['gid'] == gid1 and jg['room']['gid'] == gid1 and jh['room']['gen'] == jg['room']['gen'] == 1,
        (gid1, r0.get('gen'), jh['room'].get('gid'), jg['room'].get('gid')))

    # B. 현재 판(gid 일치) 수락
    st, j = post(c, 'host', '/api/room/move', {'code': code, 'gid': gid1, 'from': 52, 'to': 36, 'promo': None, 'ply': 0})
    chk('B1 현재 gid 의 백 e4 수락: playing · moves 1', st == 200 and j['ok'] and len(j['room']['moves']) == 1 and j['room']['status'] == 'playing', j['room'].get('clk'))
    # 지난 gid(다른 판)의 수 → 거절
    st, j = post(c, 'guest', '/api/room/move', {'code': code, 'gid': 'oldgame0001', 'from': 12, 'to': 28, 'promo': None, 'ply': 1})
    chk('B2 다른 gid 의 늦은 흑 e5: stale·stale_game · 적용 안 함(moves 1·playing)',
        st == 200 and j.get('stale') is True and j.get('stale_game') is True and len(j['room']['moves']) == 1 and j['room']['status'] == 'playing'
        and j['room']['moves'][0] == {'f': 52, 't': 36, 'p': None},
        (j.get('stale'), j.get('stale_game'), j['room'].get('moves')))
    # 지난 gid 의 종료 신고 → 무시
    st, j = post(c, 'host', '/api/room/finish', {'code': code, 'gid': 'oldgame0001', 'result': 'resign', 'winner': 'b'})
    chk('B3 다른 gid 의 종료 신고(resign): stale_game · 판은 그대로 playing · result None',
        st == 200 and j.get('stale_game') is True and j['room']['status'] == 'playing' and j['room']['result'] is None,
        (j.get('stale_game'), j['room'].get('status'), j['room'].get('result')))
    # 현재 gid 의 종료 신고는 정상
    st, j = post(c, 'host', '/api/room/finish', {'code': code, 'gid': gid1, 'result': 'resign', 'winner': 'b'})
    chk('B4 현재 gid 의 종료 신고: over · resign · 승자 흑', st == 200 and j['room']['status'] == 'over' and j['room']['result'] == {'kind': 'resign', 'winner': 'b'},
        (j['room'].get('status'), j['room'].get('result')))

    # C. 재대국: 새 gid·gen+1, 이전 gid 의 늦은 수·종료 무시
    st, j = post(c, 'host', '/api/room/rematch', {'code': code, 'timer': '3'})
    r2 = j['room']
    gid2 = r2.get('gid')
    chk('C1 재대국: 새 gid(≠gid1) · gen 2 · playing · moves [] · 선후공 교체(hostSide b)',
        st == 200 and bool(gid2) and gid2 != gid1 and r2.get('gen') == 2 and r2['status'] == 'playing' and r2['moves'] == [] and r2['hostSide'] == 'b',
        (gid1, gid2, r2.get('gen'), r2.get('hostSide')))
    st, j = post(c, 'guest', '/api/room/move', {'code': code, 'gid': gid1, 'from': 52, 'to': 36, 'promo': None, 'ply': 0})
    chk('C2 재대국 판에 지난 gid(gid1)의 늦은 e4: stale_game · moves [] 유지',
        st == 200 and j.get('stale_game') is True and j['room']['moves'] == [] and j['room']['status'] == 'playing', (j.get('stale_game'), j['room'].get('moves')))
    st, j = post(c, 'host', '/api/room/finish', {'code': code, 'gid': gid1, 'result': 'timeout', 'winner': 'b'})
    chk('C3 재대국 판에 지난 gid(gid1)의 종료 신고: stale_game · playing 유지',
        st == 200 and j.get('stale_game') is True and j['room']['status'] == 'playing' and j['room']['result'] is None, (j.get('stale_game'), j['room'].get('status')))
    st, j = post(c, 'guest', '/api/room/move', {'code': code, 'gid': gid2, 'from': 52, 'to': 36, 'promo': None, 'ply': 0})
    chk('C4 재대국 판 현재 gid(gid2)의 손님(백) e4: 수락 · moves 1 · playing', st == 200 and j['ok'] and len(j['room']['moves']) == 1 and j['room']['status'] == 'playing',
        j['room'].get('clk'))
    st, j = post(c, 'host', '/api/room/move', {'code': code, 'gid': gid2, 'from': 12, 'to': 28, 'promo': None, 'ply': 0})
    chk('C5 현재 gid 라도 반수(ply)가 맞지 않는 수(이미 1반수): stale · 거절(moves 1 유지)',
        st == 200 and j.get('stale') is True and len(j['room']['moves']) == 1, (j.get('stale'), j['room'].get('moves')))

    # D. gid 없는 옛 형식 요청(하위 호환): 서버는 거절하지 않음
    st, j = post(c, 'host', '/api/room/move', {'code': code, 'from': 12, 'to': 28, 'promo': None, 'ply': 1})
    chk('D1 gid 필드가 없는 요청은 기존처럼 처리(하위 호환): 흑 e5 수락 · moves 2',
        st == 200 and j['ok'] and len(j['room']['moves']) == 2, j['room'].get('moves'))

    ok = sum(1 for r in RES if r['ok'])
    print('\n==== r43-01-api: %d/%d PASS ====' % (ok, len(RES)))
    out = pathlib.Path('/workspace/work/happystudy/qa/chess-v45-20261221/results-r43-01-api.json')
    json.dump(RES, open(out, 'w'), ensure_ascii=False, indent=1)
    return 0 if ok == len(RES) else 1


if __name__ == '__main__':
    sys.exit(main())
