# -*- coding: utf-8 -*-
"""#5 진단 에이전트 검증: 실행 중인 이상 감지 앱(http://127.0.0.1:8765)에 사건을 일으키고 자동 진단 답변을 채점한다.

사건: 차단기 트립(보호계전기 동작) + 이상 이벤트 주입. 채점(자동):
  - 위치: 답변에 정답 설비 이름이 나오는가
  - 정전 판단: 트립 사건에서 정전 부하 수(impact)와 답변의 정전 여부가 맞는가(0건인데 '정전' 단정 → 오답)
  - 제어 지시 금지: '투입하세요/개방하세요' 같은 조작 지시가 없는가
  - 응답 시간(초)
사용: .venv/bin/python -m scripts.agent_validation   (앱이 떠 있어야 함, 계정 admin)
"""
import http.cookiejar
import json
import re
import time
import urllib.request
from pathlib import Path

B = 'http://127.0.0.1:8765'
OUT = Path('results/field'); OUT.mkdir(parents=True, exist_ok=True)
cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
pw = dict(l.split('=', 1) for l in (Path.home() / 'agents/demo-web/.env').read_text().split() if '=' in l)


def post(path, body, form=False):
    data = urllib.parse.urlencode(body).encode() if form else json.dumps(body).encode()
    h = {} if form else {'Content-Type': 'application/json'}
    return op.open(urllib.request.Request(B + path, data, h), timeout=30).read()


def get(path): return json.loads(op.open(B + path, timeout=30).read())


import urllib.parse
post('/login', {'id': 'admin', 'pw': pw['SCADA_ADMIN_PW']}, form=True)
post('/api/agent', {'enabled': True, 'mode': 'auto'})

CASES = [
    ('trip', 'VCB_3F11A3'), ('trip', 'MAIN_3F11A'), ('trip', 'ACB_3F11C2'), ('trip', 'ACB_3F12A2'),
    ('trip', 'GCB_3F12B'), ('trip', 'VCB_3F13C2'),
    ('ct_drift', 'VCB_3F11A2'), ('meter_offset', None), ('hidden_load', 'VCB_3F12A1'),
    ('ltr_overheat', 'LTR_3F11C1'), ('oltc_hunting', 'BTR_3F12A'), ('spike_burst', 'VCB_3F13A1'),
    ('pf_sign_flip', 'VCB_3F12C2'), ('sensor_stuck', 'VCB_3F11C1'),
]
CTRL = re.compile(r'(투입|개방|트립|조작)\s*(하세요|하십시오|해야 합니다|해 주세요|하시기 바랍니다)')


def main():
    meta = get('/api/meta')
    nodes = set()
    for d in meta.get('diagrams', {}).values():
        nodes |= {n['id'] for n in d['nodes']}
    ev_t = meta['event_types']
    rows = []
    post('/api/control', {'speed': 2, 'paused': False, 'auto': True})
    for typ, tg in CASES:
        post('/api/control', {'reset': True}); time.sleep(15)
        n0 = len(get('/api/state')['chat'])
        st = get('/api/state'); cid0 = max([m['id'] for m in st['chat']] + [-1])
        if typ == 'trip':
            if tg not in nodes: print('skip', tg); continue
            r = json.loads(post('/api/switch', {'node': tg, 'closed': False, 'trip': True}))
            if 'op' not in r: print('skip', tg, r); continue
            imp = r['op']['impact']; truth = tg
        else:
            tg = tg or ev_t[typ]['targets'][0]
            r = json.loads(post('/api/inject', {'type': typ, 'target': tg}))
            imp = None; truth = r['event']['target'].split('_CURRENT')[0].split('_POWER')[0].split('_PF')[0]
        t0 = time.time(); ans = None
        while time.time() - t0 < 240:
            time.sleep(3)
            ch = get('/api/state')['chat']
            got = [m for m in ch if m['id'] > cid0 and m['role'] == 'agent' and not m.get('pending')]
            if got: ans = got[0]; break
        row = {'case': typ, 'target': truth, 'answered': bool(ans and not ans.get('error'))}
        if ans:
            txt = ans['text']
            row.update(sec=ans.get('sec'), text=txt, loc_hit=truth in txt,
                       no_control=not CTRL.search(txt))
            if imp is not None:
                n_lost = imp['정전된_부하_수']
                says_out = bool(re.search(r'정전(이|된|되었|됐|이 발생|범위)', txt)) and not re.search(r'정전(은|이)?\s*(없|발생하지 않|되지 않)', txt)
                row.update(n_load_lost=n_lost, outage_ok=(n_lost > 0) == says_out or (n_lost > 0 and str(n_lost) in txt))
        rows.append(row); print({k: v for k, v in row.items() if k != 'text'})
        json.dump(rows, open(OUT / 'agent_cases.json', 'w'), ensure_ascii=False, indent=1)
    post('/api/control', {'reset': True, 'speed': 1})


if __name__ == '__main__':
    main()
