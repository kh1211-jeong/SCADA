# -*- coding: utf-8 -*-
"""#5 검증 보충: 이상 유형별 이상 점수 추이(발생 전 30분 ~ 종료 후 20분)를 기록해 validation.json의 traces를 교체."""
import json
from pathlib import Path
import pandas as pd
from demo.engine import Engine, EVENT_TYPES

cs = pd.read_csv('results/field/cases.csv')
e = Engine(start_day=30, start_hour=8)
for _ in range(60): e.step()
tr = {}
for typ in ('hidden_load', 'ct_drift', 'spike_burst', 'pf_sign_flip'):
    tg = cs[(cs.type == typ) & cs.detected].target.iloc[0]
    sc = []
    for _ in range(30): e.step(); sc.append(e.scores[-1][1])
    e.inject(typ, tg); dur = int(EVENT_TYPES[typ]['minutes'])
    for _ in range(dur + 20): e.step(); sc.append(e.scores[-1][1])
    tr[typ] = {'target': tg, 'inject_idx': 30, 'dur': dur, 'score': [round(x, 1) for x in sc]}
    e.reset_events()
    for _ in range(60): e.step()
    print(typ, tg, max(sc))
p = Path('results/field/validation.json'); v = json.load(open(p)); v['traces'] = tr
json.dump(v, open(p, 'w'), ensure_ascii=False, indent=1, default=float)
