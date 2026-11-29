# -*- coding: utf-8 -*-
"""#5 최종 보고서·발표 그림 → results/report5/

  fig5_journey.png  단계별 고도화 효과(운영 임계 탐지 정확도·오경보율)   ← results/report3/analysis.json
  fig5_lite.png     경량화 단계별 크기·추론 시간·정확도·원인 적중      ← results/fmcs_v2/lite/eval.json
  fig5_field.png    현장 적용 검증: 이상 유형별 탐지율·원인 설비 적중  ← results/field/validation.json
  fig5_trace.png    현장 적용 검증: 이상 점수 추이 사례                ← results/field/validation.json
  fig5_deploy.png   현장 적용 구성도
사용: python -m scripts.report_figs5
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np

from scripts.report_figs import NAVY, ORANGE, RED, GREY
from scripts.report_figs4 import box, arrow, PINK, LIGHT

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results' / 'report5'; OUT.mkdir(parents=True, exist_ok=True)
A = json.load(open(ROOT / 'results' / 'report3' / 'analysis.json'))
E = json.load(open(ROOT / 'results' / 'fmcs_v2' / 'lite' / 'eval.json'))
V = json.load(open(ROOT / 'results' / 'field' / 'validation.json')) if (ROOT / 'results/field/validation.json').exists() else None

TYPE_KO = {'ct_drift': '전류 계기 비율 오차', 'pt_drift': '전압 계기 비율 오차', 'sensor_stuck': '측정값 고착', 'spike_burst': '전류 순간 급등',
           'pf_sign_flip': '역률 부호 반전', 'meter_offset': '전력량계 치우침', 'hidden_load': '계량 안 되는 부하',
           'ltr_overheat': '변압기 과열', 'oltc_hunting': '탭 절환기 반복 동작', 'voltage_sag': '수전 전압 강하', 'comm_loss': '통신 두절'}
NAME2TYPE = {}


def save(fig, name):
    fig.savefig(OUT / name, dpi=220, bbox_inches='tight'); plt.close(fig); print('saved', OUT / name)


def clean(ax):
    ax.spines[['top', 'right']].set_visible(False); ax.tick_params(labelsize=7)


def fig_journey():
    ab = A['ablation']
    lab = ['1차 기초\n모델', '+시간 창', '+정규화·\n상위 평균', '+물리식\n잔차', '+전력 균형\n잔차', '+강건\n정규화', '+운전 변동\n제외', ]
    f1 = [r['F1op'] for r in ab[:7]]; far = [r['FAR_op'] for r in ab[:7]]
    lab.append('그래프 편차\n신경망'); f1.append(A['fmcs']['gdn']['F1op']); far.append(A['fmcs']['gdn']['FAR_op'])
    x = np.arange(len(lab))
    fig, ax = plt.subplots(figsize=(7.4, 2.7))
    cols = [GREY] + [NAVY] * 6 + [ORANGE]
    ax.bar(x, f1, color=cols, width=0.62)
    for i, v in enumerate(f1): ax.text(i, v + 0.012, f'{v:.3f}', ha='center', fontsize=7, color='#1d2433')
    ax.set_ylim(0, 0.78); ax.set_ylabel('운영 임계 탐지 정확도', fontsize=7.5); ax.set_xticks(x); ax.set_xticklabels(lab, fontsize=6.6)
    clean(ax)
    a2 = ax.twinx(); a2.plot(x, [v * 100 for v in far], color=RED, marker='o', ms=3.5, lw=1.2)
    for i, v in enumerate(far): a2.text(i - 0.38, v * 100 + 3.5, f'{v * 100:.0f}%', fontsize=6.2, color=RED)
    a2.set_ylim(0, 100); a2.set_ylabel('운전 변동 오경보율(%)', fontsize=7.5, color=RED); a2.tick_params(labelsize=7, colors=RED)
    a2.spines[['top']].set_visible(False)
    ax.axvspan(2.5, 5.5, color='#EEF2F9', zorder=-1); ax.text(4, 0.72, '데이터 고도화', ha='center', fontsize=7.5, color=NAVY, fontweight='bold')
    ax.axvspan(5.5, 7.5, color='#FFF6E8', zorder=-1); ax.text(6.5, 0.72, '운전 맥락 + 모델 고도화', ha='center', fontsize=7.5, color='#b06a00', fontweight='bold')
    save(fig, 'fig5_journey.png')


LITE = {'GDN-prior': '기준', 'GDN-lite': '①축소', 'GDN-lite-KD': '②증류', 'GDN-lite-KD-int8': '③8비트', 'GDN-lite-KD-fp16': '④16비트'}


def fig_lite():
    ms = list(LITE)
    fig, axs = plt.subplots(1, 4, figsize=(7.6, 2.35))
    specs = [('size_kb', '저장 크기 (KB)', '{:.0f}'), ('latency_ms', '1회 판정 시간 (ms)', '{:.2f}'),
             ('F1op', '운영 임계 탐지 정확도', '{:.3f}'), ('node_top3', '원인 설비 상위 3 적중', '{:.0%}')]
    for ax, (k, t, f) in zip(axs, specs):
        v = [E[m][k] for m in ms]
        ax.bar(range(len(ms)), v, color=[GREY if m == 'GDN-prior' else (ORANGE if m.endswith('fp16') else NAVY) for m in ms], width=0.66)
        ax.set_xticks(range(len(ms))); ax.set_xticklabels([LITE[m] for m in ms], fontsize=5.6)
        ax.set_title(t, fontsize=7.5, fontweight='bold')
        for i, x in enumerate(v): ax.text(i, x, f.format(x), ha='center', va='bottom', fontsize=6)
        ax.set_ylim(0, max(v) * 1.22); clean(ax); ax.tick_params(axis='y', labelsize=6)
    fig.tight_layout(w_pad=0.8)
    fig.text(0.5, -0.04, '기준 = 은닉 64·이웃 24 / ① 은닉 16·이웃 12로 축소 / ② ①+지식 증류 / ③ ②+8비트 정수 양자화 / ④ ②+16비트 저장(최종)',
             ha='center', fontsize=6.3, color=GREY)
    save(fig, 'fig5_lite.png')


def fig_field():
    bt = V['cases']['by_type']
    import pandas as pd
    df = pd.read_csv(ROOT / 'results' / 'field' / 'cases.csv')
    g = df.groupby('type').agg(det=('detected', 'mean'), near=('near', lambda s: s.dropna().astype(bool).mean() if s.notna().any() else np.nan),
                               top3=('top3', lambda s: s.dropna().astype(bool).mean() if s.notna().any() else np.nan),
                               delay=('delay_min', 'median')).reset_index()
    g = g.sort_values('det')
    y = np.arange(len(g))
    fig, axs = plt.subplots(1, 2, figsize=(7.4, 2.9), gridspec_kw={'width_ratios': [1.5, 1]})
    ax = axs[0]
    ax.barh(y + 0.2, g.det * 100, height=0.38, color=NAVY, label='탐지율')
    ax.barh(y - 0.2, g.top3.fillna(0) * 100, height=0.38, color=ORANGE, label='원인 설비 상위 3 적중(탐지된 사례)')
    for i, (d, t) in enumerate(zip(g.det, g.top3)):
        ax.text(d * 100 + 1, i + 0.2, f'{d * 100:.0f}%', va='center', fontsize=6)
        if t == t: ax.text(t * 100 + 1, i - 0.2, f'{t * 100:.0f}%', va='center', fontsize=6, color='#b06a00')
    ax.set_yticks(y); ax.set_yticklabels([TYPE_KO.get(t, t) for t in g.type], fontsize=7); ax.set_xlim(0, 118)
    ax.set_xlabel('%', fontsize=7); ax.legend(fontsize=6, loc='lower right', frameon=False); clean(ax)
    ax.set_title('이상 유형별 탐지율·원인 설비 적중', fontsize=7.5, fontweight='bold')
    ax = axs[1]
    d = g.dropna(subset=['delay'])
    ax.barh(np.arange(len(d)), d.delay, color=PINK, height=0.55)
    for i, v in enumerate(d.delay): ax.text(v + 0.5, i, f'{v:.0f}분', va='center', fontsize=6)
    ax.set_yticks(np.arange(len(d))); ax.set_yticklabels([TYPE_KO.get(t, t) for t in d.type], fontsize=7)
    ax.set_title('발생 → 경보까지(중앙값, 분)', fontsize=7.5, fontweight='bold'); clean(ax)
    ax.set_xlim(0, max(d.delay) * 1.3)
    fig.tight_layout(w_pad=1.0)
    save(fig, 'fig5_field.png')


def fig_trace():
    tr = V['traces']
    keys = [k for k in ('hidden_load', 'ct_drift', 'spike_burst', 'pf_sign_flip') if k in tr]
    fig, axs = plt.subplots(1, len(keys), figsize=(7.4, 1.9), sharey=True)
    thr = V['quiet']['thr']
    for ax, k in zip(np.atleast_1d(axs), keys):
        t = tr[k]; s = np.maximum(np.array(t['score']), 0.5)
        x = np.arange(len(s)) - t['inject_idx']
        ax.axvspan(0, t['dur'], color='#FBE9D0', zorder=-1)
        ax.plot(x, s, color=NAVY, lw=1); ax.axhline(thr, color=RED, ls='--', lw=0.8)
        ax.set_yscale('log'); ax.set_title(f"{TYPE_KO[k]}\n({t['target']})", fontsize=6.8); clean(ax)
        ax.set_xlabel('발생 후 경과(분)', fontsize=6.3)
    np.atleast_1d(axs)[0].set_ylabel('이상 점수(로그)', fontsize=7)
    np.atleast_1d(axs)[0].text(0.02, thr * 1.25, f'경보 기준 {thr:.0f}', fontsize=6, color=RED, transform=np.atleast_1d(axs)[0].get_yaxis_transform())
    fig.tight_layout(w_pad=0.5)
    save(fig, 'fig5_trace.png')


def fig_deploy():
    fig, ax = plt.subplots(figsize=(7.4, 2.9)); ax.set_xlim(-0.01, 1.01); ax.set_ylim(0, 1); ax.axis('off')
    ax.add_patch(FancyBboxPatch((0.0, 0.02), 0.828, 0.94, boxstyle='round,pad=0.005', fc='#F7F8FB', ec='#c6ccd8', ls='--'))
    ax.text(0.01, 0.92, '감시 서버 (제어망과 분리, 일반 프로세서) — 언어 모델만 외부 호출', fontsize=6.8, color=GREY)
    box(ax, 0.02, 0.55, 0.16, 0.30, '설비 감시 시스템\n(WinCC OA)\n측정값·개폐 상태', fs=6.6)
    box(ax, 0.22, 0.55, 0.16, 0.30, '1분 집계 + 피처\n물리식 잔차\n전력 균형 잔차', fs=6.6)
    box(ax, 0.42, 0.55, 0.16, 0.30, '경량 그래프 모델\n(78 KB)\n매 분 이상 점수', fc='#FFF3E0', ec=ORANGE, fs=6.6)
    box(ax, 0.22, 0.10, 0.16, 0.30, '운전 규칙\n인터록·과부하 보호\n백업 부하율 예측', fs=6.6)
    box(ax, 0.42, 0.10, 0.16, 0.30, '조회 도구 서버\n(모델 컨텍스트 프로토콜)\n읽기 전용 10종', fs=6.4)
    box(ax, 0.66, 0.55, 0.15, 0.30, '진단 에이전트\n도구 호출·근거 정리\n(제어 기능 없음)', fc='#F6E7EF', ec=PINK, fs=6.4)
    box(ax, 0.85, 0.55, 0.15, 0.30, '대규모 언어 모델\n(Gemini, 중계기 경유)\n내부 설치형으로\n교체 가능', fs=6.1)
    box(ax, 0.66, 0.10, 0.34, 0.30, '운영자 웹 화면 (로그인·권한 분리)\n단선 계통도 · 실시간 값 · 경보 · 이상 점수 추이\n진단 채팅 · 실시간 해설', fs=6.4)
    arrow(ax, (0.18, 0.70), (0.22, 0.70)); arrow(ax, (0.38, 0.70), (0.42, 0.70))
    arrow(ax, (0.50, 0.40), (0.50, 0.55), NAVY, style='<|-'); arrow(ax, (0.38, 0.25), (0.42, 0.25))
    arrow(ax, (0.58, 0.78), (0.66, 0.78), ORANGE, ls='--'); ax.text(0.62, 0.81, '경보 3분\n지속 시', fontsize=5.6, color=ORANGE, ha='center', va='bottom')
    arrow(ax, (0.58, 0.25), (0.69, 0.55), PINK, style='<|-|>'); ax.text(0.615, 0.43, '도구\n호출', fontsize=5.6, color=PINK, ha='center')
    arrow(ax, (0.81, 0.70), (0.85, 0.70), PINK, style='<|-|>')
    arrow(ax, (0.775, 0.55), (0.775, 0.40), PINK, style='<|-|>')
    save(fig, 'fig5_deploy.png')


if __name__ == '__main__':
    fig_journey(); fig_lite(); fig_deploy()
    if V: fig_field(); fig_trace()
