# -*- coding: utf-8 -*-
"""#5 현장 적용 검증: 이상 감지 앱의 실시간 엔진(demo/engine.py)을 그대로 돌려 측정한다.

A. 평상 운전(설비 자동 개폐 + 운영자 절체 조작 포함) N일 → 하루 오경보 수
B. 이상 사례: 이벤트 11종 × 대상 4곳 → 탐지 여부, 탐지까지 시간(분), 원인 설비 적중(상위 3개 / 2단계 이웃)
C. 운전 규칙: 병렬 금지 인터록, 단로기 트립 차단, 백업 과부하 보호 트립 시간
D. 처리 시간: 1분 처리(측정 계산 + 모델 추론) 소요

사용: PYTHONPATH=. .venv/bin/python -m scripts.field_validation  → results/field/validation.json, cases.csv
"""
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from demo.engine import Engine, EVENT_TYPES
from demo.grid_rules import overload_minutes

OUT = Path('results/field'); OUT.mkdir(parents=True, exist_ok=True)
RNG = np.random.default_rng(11)
N_PER_TYPE, QUIET_DAYS, COOL = 4, 3, 60


def targets(e, kind):
    N = e.nodes
    analog = set(e.tags.NODE[e.tags.QUANTITY == 'POWER'])
    return {'analog': sorted(analog), 'acb': sorted(n for n in analog if N.at[n, 'etype'] == 'ACB'),
            'feeder': sorted(n for n in analog if N.at[n, 'etype'] == 'VCB_FEEDER'),
            'ltr': sorted(N.index[N.etype == 'LTR']), 'btr': sorted(N.index[N.etype == 'BTR']), 'bus': ['BUS_154kV']}[kind]


def hops(e, a, b, k=2):
    fr, seen = {a}, {a}
    for _ in range(k):
        fr = {m for u in fr for m in e.adj.get(u, ())} - seen; seen |= fr
    return b in seen


def run(e, n):
    for _ in range(n): e.step()


def main():
    e = Engine(start_day=30, start_hour=8)
    run(e, 60)
    res = {}

    # ---------------------------------------------------------- D. 처리 시간
    ts = []
    for _ in range(120):
        t0 = time.perf_counter(); e.step(); ts.append((time.perf_counter() - t0) * 1000)
    W = torch.zeros(1, 15, len(e.fb.cols))
    inf = []
    with torch.no_grad():
        for _ in range(200):
            t0 = time.perf_counter(); e.model(W); inf.append((time.perf_counter() - t0) * 1000)
    res['latency'] = {'step_ms_median': float(np.median(ts)), 'step_ms_p95': float(np.percentile(ts, 95)),
                      'infer_ms_median': float(np.median(inf)), 'cpu_threads': torch.get_num_threads(),
                      'model_kb': round((Path('results/fmcs_v2/lite') / e.model_info['weights']).stat().st_size / 1024, 1)}
    print('latency', res['latency'])

    # ---------------------------------------------------------- A. 평상 운전 오경보
    mains = sorted(n for n in e.plant.sw_idx if e.plant.etype[n] == 'MAIN')
    a0, ops0 = len(e.alarms), len(e.ops)
    transfers = 0
    for d in range(QUIET_DAYS):
        for h in range(24):
            if h in (10, 16):          # 하루 2회 백업 절체 훈련: 주 차단기 개방 → 연계 투입 → 60분 → 복귀
                m = mains[RNG.integers(len(mains))]
                e.switch(m, False, who='운영자(절체)')
                tie = [n for n in e.plant.sw_idx if e.plant.etype[n] == 'TIE' and not e.sim.state[e.plant.sw_idx[n]]]
                ok = [t for t in tie if not e.switch(t, True, who='운영자(절체)').get('error')][:1]
                run(e, 60); e.reset_events(); transfers += 1
                run(e, 0)
            run(e, 60 if h not in (10, 16) else 0)
    qa = e.alarms[a0:]
    tr_times = [pd.Timestamp(o['time']) for o in e.ops[ops0:] if '절체' in o['by']]
    near_tr = sum(1 for a in qa if any(0 <= (pd.Timestamp(a['start']) - t).total_seconds() / 60 <= 90 for t in tr_times))
    res['quiet'] = {'days': QUIET_DAYS, 'minutes': QUIET_DAYS * 1440, 'alarms': len(qa), 'alarms_near_transfer': near_tr, 'alarm_list': [e.alarm_view(a) for a in qa], 'alarms_per_day': len(qa) / QUIET_DAYS,
                    'operator_transfers': transfers, 'switch_ops': len(e.ops) - ops0,
                    'scores_p99': float(np.percentile([s for _, s, _ in list(e.scores)[-QUIET_DAYS * 1440:]], 99)),
                    'thr': e.thr}
    print('quiet', res['quiet'])

    # ---------------------------------------------------------- B. 이상 사례
    cases, traces = [], {}
    for typ, spec in EVENT_TYPES.items():
        cand = targets(e, spec['targets'])
        picks = cand if len(cand) <= N_PER_TYPE else list(RNG.choice(cand, N_PER_TYPE, replace=False))
        for tg in picks:
            e.reset_events(); run(e, 20)
            a0, t_inj = len(e.alarms), e.minute
            s0 = len(e.scores)
            r = e.inject(typ, tg)
            dur = int(spec['minutes'])
            run(e, dur + 15)
            new = [a for a in e.alarms[a0:]]
            node = r['event']['target']
            node = node.rsplit('_', 1)[0] if node.endswith(('_CURRENT', '_POWER', '_VOLTAGE', '_PF')) else node
            det = new[0] if new else None
            row = {'type': typ, 'name': spec['name'], 'target': node, 'minutes': dur, 'detected': bool(det)}
            if det:
                st = pd.Timestamp(det['start']); t_i = pd.Timestamp(r['event']['start'])
                v = e.alarm_view(det)
                row.update(delay_min=(st - t_i).total_seconds() / 60 + 3, peak=det['peak_score'], top_nodes=v['top_nodes'],
                           top1=v['top_nodes'][:1] == [node], top3=node in v['top_nodes'],
                           near=any(hops(e, node, x) for x in v['top_nodes']), alarm_minutes=det['minutes'])
            sc = [s for _, s, _ in list(e.scores)[s0 - 30:]]
            if typ not in traces and det: traces[typ] = {'target': node, 'inject_idx': 30, 'dur': dur, 'score': [round(x, 1) for x in sc]}
            cases.append(row); print(row)
            e.sc.events = [x for x in e.sc.events if x['end'] < e.t]
            run(e, COOL)
    df = pd.DataFrame(cases); df.to_csv(OUT / 'cases.csv', index=False)
    by = df.groupby('name').agg(n=('detected', 'size'), det=('detected', 'mean'), delay=('delay_min', 'median'),
                                top3=('top3', 'mean'), near=('near', 'mean')).reset_index()
    d = df[df.detected]
    res['cases'] = {'n': len(df), 'detected': int(df.detected.sum()), 'recall': float(df.detected.mean()),
                    'delay_median': float(d.delay_min.median()), 'top1': float(d.top1.mean()), 'top3': float(d.top3.mean()),
                    'near2': float(d.near.mean()), 'by_type': by.fillna(-1).to_dict('records')}
    res['traces'] = traces

    # ---------------------------------------------------------- C. 운전 규칙
    e.reset_events(); run(e, 10)
    ties = [n for n in e.plant.sw_idx if e.plant.etype[n] in ('TIE', 'XCB') and not e.sim.state[e.plant.sw_idx[n]]]
    blocked = sum(1 for t in ties if e.switch(t, True).get('interlock') == 'no_parallel')
    for t in ties:     # 막히지 않은 것은 원복
        if e.sim.state[e.plant.sw_idx[t]]: e.switch(t, False)
    dis = [n for n in e.plant.sw_idx if e.plant.etype[n] == 'DIS']
    dis_blk = sum(1 for n in dis if e.switch(n, False, trip=True).get('error'))
    # 백업 과부하: 저압 변압기 1차를 열고 저압 연계로 이웃 저압 변압기가 백업 → 보호 트립까지 시간
    ov = {}
    e.reset_events(); run(e, 10)
    m0 = len(e.ops)
    for f in sorted(n for n in e.plant.sw_idx if e.plant.etype[n] == 'VCB_FEEDER'):
        e.switch(f, False, who='운영자(절체)')
        lv = [n for n in e.plant.sw_idx if e.plant.etype[n] == 'TIE' and not e.sim.state[e.plant.sw_idx[n]]]
        cand = [(t, e.impact(t, True)['backup']) for t in lv]
        cand = [(t, bk) for t, bk in cand if bk and bk[0]['변압기'].startswith('LTR') and bk[0]['예상_%'] > 115]
        if cand: break
        e.switch(f, True, who='운영자')
    if cand:
        t, bk = cand[0]
        e.switch(t, True, who='운영자(절체)')
        t0, trip, pk = e.minute, None, 0
        for _ in range(120):
            e.step()
            pk = max(pk, float(e.last.get(f"{bk[0]['변압기']}_LOAD", 0) or 0))
            tr = [o for o in e.ops[m0:] if o.get('cause', '').startswith('과부하')]
            if tr: trip = (e.minute - t0, tr[0]); break
        ov = {'opened': f, 'tie': t, 'backup': bk, 'peak_load_pct': pk, 'trip_after_min': trip[0] if trip else None,
              'tripped': trip[1]['node'] if trip else None, 'cause': trip[1].get('cause') if trip else None,
              'curve_min_at_forecast': overload_minutes(bk[0]['예상_%'])}
    res['rules'] = {'parallel_attempts': len(ties), 'parallel_blocked': blocked, 'dis_trip_attempts': len(dis),
                    'dis_trip_blocked': dis_blk, 'overload': ov}
    print('rules', res['rules'])
    json.dump(res, open(OUT / 'validation.json', 'w'), ensure_ascii=False, indent=1, default=float)


if __name__ == '__main__':
    main()
