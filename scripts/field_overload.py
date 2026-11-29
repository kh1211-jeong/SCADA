# -*- coding: utf-8 -*-
"""#5 검증 보충: 저압 연계 백업 과부하 → 보호 동작(반한시 트립) 시간 측정. results/field/validation.json의 rules.overload에 병합."""
import json
from pathlib import Path
from demo.engine import Engine
from demo.grid_rules import overload_minutes

e = Engine(start_day=30, start_hour=10)
for _ in range(60): e.step()
m0 = len(e.ops)
e.switch('VCB_3F11A3', False, who='운영자(절체)')
bk = [b for b in e.impact('TIE_3F11AC3', True)['backup'] if b['변압기'].startswith('LTR')]
e.switch('TIE_3F11AC3', True, who='운영자(절체)')
t0, trip, pk = e.minute, None, 0
for _ in range(120):
    e.step()
    pk = max(pk, float(e.last.get(f"{bk[0]['변압기']}_LOAD", 0) or 0))
    tr = [o for o in e.ops[m0:] if o.get('cause', '').startswith('과부하')]
    if tr: trip = (e.minute - t0, tr[0]); break
ov = {'opened': 'VCB_3F11A3', 'tie': 'TIE_3F11AC3', 'backup': bk, 'peak_load_pct': pk, 'trip_after_min': trip[0] if trip else None,
      'tripped': trip[1]['node'] if trip else None, 'cause': trip[1].get('cause') if trip else None,
      'curve_min_at_forecast': overload_minutes(bk[0]['예상_%'])}
print(ov)
p = Path('results/field/validation.json'); v = json.load(open(p)); v['rules']['overload'] = ov
json.dump(v, open(p, 'w'), ensure_ascii=False, indent=1, default=float)
