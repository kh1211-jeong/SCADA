# -*- coding: utf-8 -*-
"""#5 최종 보고서: 모델 고도화 및 경량화 성능 분석 + 데이터 고도화·경량화 내용 (docx, 표지 없음).

원칙(사용자 지시): 약어 금지, 전기·제어·감시 시스템을 모르는 사람도 읽을 수 있게 풀어 쓰고, 어려운 용어는 각주.
"FMCS"·데이터 출처 사정은 쓰지 않는다. 수치는 results/의 JSON에서 읽는다.

사용: .venv/bin/python -m scripts.build_report5  → 최종보고서_모델고도화경량화_성능분석.docx
"""
import json
import re
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.packuri import PackURI
from docx.opc.part import XmlPart
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import qn, nsdecls
from docx.shared import Pt, Twips, Cm

from scripts.build_report2 import ROOT, FONT, NAVY, GREY, LINE, _run, _spacing, _border, h1, h2, caption, note, table, figure

A = json.load(open(ROOT / 'results' / 'report3' / 'analysis.json'))
E = json.load(open(ROOT / 'results' / 'fmcs_v2' / 'lite' / 'eval.json'))
V = json.load(open(ROOT / 'results' / 'field' / 'validation.json'))
AG = json.load(open(ROOT / 'results' / 'field' / 'agent_cases.json'))
CS = pd.read_csv(ROOT / 'results' / 'field' / 'cases.csv')
R4, R5 = ROOT / 'results' / 'report4', ROOT / 'results' / 'report5'
F = A['fmcs']
T, S, K, Q8, H = (E[k] for k in ('GDN-prior', 'GDN-lite', 'GDN-lite-KD', 'GDN-lite-KD-int8', 'GDN-lite-KD-fp16'))

# ---------------------------------------------------------------- 각주
FN = {
    '수배전': '수배전(受配電): 한국전력에서 받은 높은 전압의 전기를 공장 안에서 쓸 수 있는 낮은 전압으로 바꿔 각 설비로 나눠 보내는 일. kV(킬로볼트)는 전압 단위로 1 kV = 1,000 V.',
    '차단기': '차단기: 전기가 흐르는 길을 열고 닫는 대형 스위치. 이상 전류가 흐르면 보호 장치의 명령으로 자동으로 열려 사고가 번지지 않게 막는다. 닫힘을 "투입", 열림을 "개방"이라 한다.',
    '변압기': '변압기: 전압을 바꾸는 설비. 이 공장에는 154kV를 6.6kV로 낮추는 주 변압기와 6.6kV를 220V로 낮추는 저압 변압기가 있다.',
    '설비 감시 시스템': '설비 감시 시스템: 공장 전기 설비의 전압·전류·차단기 상태 등을 수 초마다 수집해 화면에 보여 주고 기록하는 시스템. 이 과제의 현장은 지멘스 WinCC OA 제품을 쓴다.',
    '역률': '역률: 공급된 전력 중 실제로 일을 하는 데 쓰인 비율(0~1). 전동기처럼 코일이 많은 부하에서 낮아진다.',
    '측정값 계기': '계기용 변류기·변압기: 수천 암페어의 큰 전류나 수천 볼트의 높은 전압을 계측기가 읽을 수 있는 작은 값으로 줄여 주는 측정용 장치. 비율이 틀어지면 측정값이 실제와 다르게 기록된다.',
    '탭 절환기': '탭 절환기: 변압기 권선의 연결 위치(탭)를 바꿔 출력 전압을 조절하는 장치. 고장 나면 탭을 계속 올렸다 내렸다 하는 "헌팅"이 생긴다.',
    '비지도': '비지도 학습: 정답(이상/정상 표시)이 없는 데이터로 학습하는 방식. 정상 운전 기록만으로 "평소 모습"을 배우고, 평소와 다른 정도를 이상 점수로 쓴다.',
    '오토인코더': '오토인코더: 입력을 작은 크기로 압축했다가 다시 복원하도록 학습하는 신경망. 정상 데이터만 학습하므로 이상 데이터는 복원이 잘 안 되어 복원 오차가 커진다.',
    '그래프 편차 신경망': '그래프 편차 신경망(Graph Deviation Network): 2021년 미국 인공지능 학회(AAAI)에서 발표된 다변량 시계열 이상 탐지 방법. 센서 사이의 관계를 그래프(점과 선)로 표현해, 각 센서 값을 관련된 이웃 센서들의 값으로 예측하고 예측과 실제의 차이(편차)로 이상을 찾는다.',
    '탐지 정확도': '탐지 정확도: 정밀도(경보 중 실제 이상 비율)와 재현율(실제 이상 중 경보가 난 비율)의 조화평균. 0~1이며 높을수록 좋다. "운영 임계"는 평가 데이터를 보지 않고 정상 운전 검증 기간 점수의 상위 1% 값으로 미리 정한 경보 기준을 뜻한다.',
    '오경보율': '운전 변동 오경보율: 차단기 개폐·부하 절체처럼 정상적인 운전 조작이 있었던 시간 중 경보가 잘못 울린 비율.',
    '판별력': '판별력(수신자 조작 특성 곡선 아래 면적): 경보 기준을 어디에 두든 이상 시점의 점수가 정상 시점보다 높게 나오는 정도. 0.5는 무작위, 1은 완벽.',
    '물리식 잔차': '물리식 잔차: 전기 법칙상 서로 맞아야 하는 측정값 사이의 어긋남. 예를 들어 3상 유효전력은 √3 × 전압 × 전류 × 역률과 같아야 하므로 두 값의 차이를 새 입력으로 쓴다.',
    '전력 균형': '전력 균형(키르히호프 전류 법칙): 한 지점으로 들어온 전기의 양은 나간 양과 같다는 법칙. 상위 차단기의 전력은 바로 아래 차단기들의 전력 합(+손실)과 같아야 하므로, 그 차이가 커지면 계량 오류나 계량되지 않는 부하를 뜻한다.',
    '강건 정규화': '강건 정규화: 평균·표준편차 대신 중앙값과 사분위 범위(상위 25%와 하위 25% 값의 차이)로 값의 크기를 맞추는 방법. 가끔 튀는 값에 기준이 흔들리지 않는다.',
    '임베딩': '임베딩: 각 센서의 특성을 학습으로 얻은 숫자 묶음(벡터)으로 나타낸 것. 비슷하게 움직이는 센서는 임베딩도 비슷해진다.',
    '주의 집중': '그래프 주의 집중(어텐션): 이웃 센서마다 "지금 예측에 얼마나 중요한지" 가중치를 계산해 가중 평균으로 정보를 모으는 연산.',
    '지식 증류': '지식 증류: 큰 모델(교사)의 예측을 작은 모델(학생)이 따라 하도록 학습시켜, 작은 모델이 혼자 배울 때보다 좋은 성능을 얻게 하는 경량화 방법.',
    '양자화': '양자화: 신경망의 숫자(보통 32비트 실수)를 8비트 정수처럼 더 적은 비트로 저장해 크기와 계산량을 줄이는 방법.',
    '대규모 언어 모델': '대규모 언어 모델: 방대한 글을 학습해 사람의 말로 질문에 답하고 글을 쓰는 인공지능(예: Google Gemini). 여기서는 "에이전트"로서 정해진 조회 도구를 스스로 호출해 근거를 모은 뒤 진단문을 쓴다.',
    '인터록': '인터록: 위험한 조작 순서를 장치가 자동으로 막는 안전 규칙. 예: 두 변압기가 각각 전기를 공급 중인 구간을 서로 잇는 차단기는 투입되지 않게 막는다(병렬 운전 방지).',
    '트립': '트립: 보호 계전기(이상 전류·과부하를 감지하는 보호 장치)의 명령으로 차단기가 자동으로 열리는 것.',
    '파라미터': '파라미터: 신경망이 학습으로 정하는 숫자(가중치)의 개수. 많을수록 모델이 크고 계산이 많다.',
}


class Notes:
    def __init__(self, doc):
        self.doc = doc; self.used = {}; self.n = 0
        xml = (f'<w:footnotes {nsdecls("w")}>'
               '<w:footnote w:type="separator" w:id="-1"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr><w:r><w:separator/></w:r></w:p></w:footnote>'
               '<w:footnote w:type="continuationSeparator" w:id="0"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr><w:r><w:continuationSeparator/></w:r></w:p></w:footnote>'
               '</w:footnotes>')
        pkg = doc.part.package
        self.part = XmlPart(PackURI('/word/footnotes.xml'), 'application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml',
                            parse_xml(xml), pkg)
        doc.part.relate_to(self.part, RT.FOOTNOTES)

    def ref(self, p, key):
        if key in self.used: return            # 같은 용어는 처음 한 번만 각주
        self.n += 1; self.used[key] = self.n; i = self.n
        fn = parse_xml(
            f'<w:footnote {nsdecls("w")} w:id="{i}"><w:p><w:pPr><w:spacing w:after="0" w:line="220" w:lineRule="auto"/></w:pPr>'
            f'<w:r><w:rPr><w:rFonts w:ascii="{FONT}" w:hAnsi="{FONT}" w:eastAsia="{FONT}"/><w:sz w:val="14"/><w:vertAlign w:val="superscript"/></w:rPr><w:footnoteRef/></w:r>'
            f'<w:r><w:rPr><w:rFonts w:ascii="{FONT}" w:hAnsi="{FONT}" w:eastAsia="{FONT}"/><w:color w:val="4A4A46"/><w:sz w:val="14"/></w:rPr><w:t xml:space="preserve"> {_esc(FN[key])}</w:t></w:r></w:p></w:footnote>')
        self.part.element.append(fn)
        r = OxmlElement('w:r'); rpr = OxmlElement('w:rPr'); va = OxmlElement('w:vertAlign'); va.set(qn('w:val'), 'superscript')
        rpr.append(va); r.append(rpr); fr = OxmlElement('w:footnoteReference'); fr.set(qn('w:id'), str(i)); r.append(fr)
        p._p.append(r)


def _esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


NT: Notes = None
TOK = re.compile(r'(\*\*.+?\*\*|\[\^[^\]]+\])')


def rich(p, text, size=10):
    for part in TOK.split(text):
        if not part: continue
        if part.startswith('**'): _run(p, part[2:-2], size, True)
        elif part.startswith('[^'): NT.ref(p, part[2:-1])
        else: _run(p, part, size)


def para(doc, text, after=90):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; _spacing(p, 0, after, 250); rich(p, text); return p


def bul(doc, text, after=45):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; _spacing(p, 0, after, 245)
    p.paragraph_format.left_indent = Cm(0.45); p.paragraph_format.first_line_indent = Cm(-0.3)
    _run(p, '· ', 10); rich(p, text); return p


def tbl(doc, rows, widths, **kw):
    """표 안의 [^용어]는 지우고, 각주는 바로 앞 문단(표 제목)에 붙인다."""
    keys = [k for r in rows for c in r for k in re.findall(r'\[\^([^\]]+)\]', str(c))]
    for k in keys: NT.ref(doc.paragraphs[-1], k)
    return table(doc, [[TOK.sub('', str(c)) if not str(c).startswith('**') else str(c) for c in r] for r in rows], widths, **kw)


def pct(x): return f'{x * 100:.0f}%'


def build(out):
    global NT
    doc = Document()
    s = doc.sections[0]
    s.page_width, s.page_height = Twips(11906), Twips(16838)
    for k in ('left_margin', 'right_margin', 'top_margin', 'bottom_margin'): setattr(s, k, Twips(1080))
    st = doc.styles['Normal']; st.font.name = FONT; st.font.size = Pt(10)
    st.element.rPr.rFonts.set(qn('w:eastAsia'), FONT)
    NT = Notes(doc)

    # 머리
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; _spacing(p, 0, 34)
    _run(p, '산업인공지능 문제해결 프로젝트 최종 보고서  —  모델 고도화 및 경량화 성능 분석', 14, True)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; _spacing(p, 0, 34)
    _run(p, '전기 설비의 연결 구조를 아는 그래프 신경망으로 이상을 찾고, 78 KB로 줄여 실시간 감시 앱과 진단 에이전트에 올렸다', 10, False, NAVY)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; _spacing(p, 0, 110); _border(p, LINE, 6, 6)
    _run(p, '대상: 반도체 공장 전력 수배전 설비(154kV 수전 → 6.6kV 배전 → 220V 저압), 설비 감시 시스템 측정 기록', 8, False, GREY)

    q = V['cases']; qq = V['quiet']; L = V['latency']
    ag_ok = sum(1 for r in AG if r.get('answered')); ag_loc = sum(1 for r in AG if r.get('loc_hit'))
    h1(doc, '요약')
    for t in [
        f"**성능 향상**: 같은 평가 기간(12일, 이상 40건)에서 운영 임계 탐지 정확도[^탐지 정확도]가 1차 기초 모델 {F['base']['F1op']:.3f} → "
        f"최종 {F['gdn']['F1op']:.3f}(약 {F['gdn']['F1op'] / F['base']['F1op']:.1f}배), 정상 운전 조작 중 오경보율[^오경보율]은 "
        f"{pct(F['base']['FAR_op'])} → {pct(F['gdn']['FAR_op'])}로 줄었다.",
        '**데이터 고도화가 가장 큰 몫**: 전기 법칙으로 만든 입력(물리식 잔차, 전력 균형 잔차)과 운전 맥락 반영이 정확도 향상의 대부분을 만들었고, '
        '모델은 그래프 편차 신경망에 계통 연결 구조를 고정해 넣어 마무리했다.',
        f"**경량화**: 저장 크기 {T['size_kb']:.0f} KB → {H['size_kb']:.0f} KB(85% 감소), 1회 판정 {T['latency_ms']:.2f} → {H['latency_ms']:.2f} ms로 줄이면서 "
        f"정확도는 오히려 {T['F1op']:.3f} → {H['F1op']:.3f}, 원인 설비 적중은 {pct(T['node_top3'])} → {pct(H['node_top3'])}로 올랐다.",
        f"**실시간 적용**: 경량 모델을 감시 앱에 올려 이상 {q['n']}건을 재현한 결과 {q['detected']}건 탐지({pct(q['recall'])}), "
        f"정상 운전 {qq['days']}일(운영자 절체 {qq['operator_transfers']}회 포함) 오경보 {qq['alarms']}건, "
        f"진단 에이전트는 자동 진단 {ag_ok}건 중 {ag_loc}건에서 원인 설비를 정확히 짚었다.",
    ]:
        bul(doc, t)

    # I
    h1(doc, 'I. 대상 설비와 데이터')
    para(doc, '대상은 반도체 공장의 수배전[^수배전] 설비다. 154kV로 받은 전기를 주 변압기[^변압기]가 6.6kV로 낮추고, 6.6kV 배전선 차단기[^차단기]를 거쳐 '
              '저압 변압기가 220V로 낮춰 생산 설비에 보낸다. 6개 계통(계통마다 주 변압기 2대와 예비 연계 경로)에 설비 277개, 연결 317개가 있다. '
              '설비 감시 시스템[^설비 감시 시스템]이 3초마다 기록하는 차단기별 유효전력·전압·전류·역률[^역률], 변압기 온도·부하율·탭 위치, 차단기 개폐 상태를 '
              '1분 단위로 모아 쓰며, 여기에 전기 법칙으로 계산한 값을 더해 1분마다 **1,077개 입력값**을 만든다.')
    para(doc, '기록 42일 중 앞 26일로 학습, 다음 4일로 경보 기준을 정하고, 마지막 12일로 평가했다. 평가 기간에는 현장에서 실제로 문제가 되는 '
              '이상 10종 40건(측정 계기 비율 오차[^측정값 계기], 측정값 고착, 전력량계 치우침, 계량되지 않는 부하, 변압기 과열, 탭 절환기[^탭 절환기] 반복 동작, '
              '수전 전압 강하 등)과 함께, 이상이 아닌 정상 운전 조작(계획 정비를 위한 차단기 개폐, 예비 경로로의 부하 절체)이 섞여 있다. '
              '이상 표시가 없는 정상 기록만으로 학습하는 비지도[^비지도] 방식이므로, 현장에 이상 사례가 적어도 적용할 수 있다.')
    caption(doc, '표 1. 성능 지표')
    tbl(doc, [['지표', '뜻', '좋은 방향'],
                ['운영 임계 탐지 정확도', '미리 정한 경보 기준으로 운영할 때 놓친 이상과 잘못 울린 경보를 함께 반영한 점수(0~1)', '높을수록'],
                ['판별력', '경보 기준과 상관없이 이상 시점 점수가 정상보다 높게 나오는 정도(0.5 = 무작위)[^판별력]', '높을수록'],
                ['운전 변동 오경보율', '정상 운전 조작 시간 중 경보가 잘못 울린 비율', '낮을수록'],
                ['원인 설비 적중', '경보 때 점수 기여가 가장 큰 설비 3개 안에 실제 고장 설비가 있는 비율', '높을수록']],
          [3.6, 10.2, 2.0])

    # II
    h1(doc, 'II. 데이터 고도화 — 전기 법칙과 운전 맥락을 입력으로')
    para(doc, '1차 기초 모델은 측정값만 넣은 오토인코더[^오토인코더]였고, 운영 임계 탐지 정확도가 '
              f"{F['base']['F1op']:.3f}에 그쳤다. 측정값 하나하나는 부하 변동만으로도 크게 움직여 이상과 정상 변동이 구분되지 않았고, "
              f"차단기 개폐 같은 정상 조작에도 {pct(F['base']['FAR_op'])}의 시간에서 경보가 울렸다. 모델을 바꾸기 전에 **입력 데이터를 먼저 고도화**했다.")
    ab = A['ablation']
    rows = [['단계', '무엇을 바꿨나', '탐지 정확도', '오경보율']]
    desc = ['측정값만 입력, 시점별 복원 오차', '최근 15분을 한 번에 보는 시계열 모델', '센서별 오차 크기 맞춤 + 가장 큰 5개 평균 + 6분 평활',
            '측정값끼리 맞아야 하는 전기 관계의 어긋남[^물리식 잔차]을 입력에 추가', '상위 차단기 전력 − 하위 차단기 전력 합[^전력 균형] 추가',
            '중앙값·사분위 범위 기준 정규화[^강건 정규화]', '개폐 조작 지점 주변 설비를 15분간 판정에서 제외']
    nm = ['1차 기초 모델', '+ 시간 창', '+ 정규화·상위 평균', '+ 물리식 잔차', '+ 전력 균형 잔차', '+ 강건 정규화', '+ 운전 맥락 반영']
    for r, n_, d in zip(ab[:7], nm, desc):
        rows.append([n_, d, f"{r['F1op']:.3f}", pct(r['FAR_op'])])
    rows.append(['+ 그래프 편차 신경망', '계통 연결을 이웃으로 고정한 그래프 모델(III장)', f"{F['gdn']['F1op']:.3f}", pct(F['gdn']['FAR_op'])])
    caption(doc, '표 2. 고도화 단계별 효과 (한 단계씩 누적, 평가 12일)')
    tbl(doc, rows, [3.4, 8.6, 1.9, 1.9], bold_rows=(8,), align_right_from=2)
    # 표 안 각주는 본문 첫 등장 위치로 옮겨 붙인다
    para(doc, '전기 법칙으로 만든 입력이 가장 효과가 컸다. 물리식 잔차[^물리식 잔차]만으로 정확도가 약 2배, 전력 균형 잔차[^전력 균형]를 더하자 '
              f"{ab[2]['F1op']:.3f} → {ab[4]['F1op']:.3f}로 3배가 되었다. 부하가 늘면 상위·하위 전력이 함께 늘어 차이는 0 근처에 머물지만, "
              '계량 오류나 계량되지 않는 부하가 생기면 차이만 도드라지기 때문이다. 강건 정규화[^강건 정규화]로 가끔 튀는 값에 기준이 흔들리지 않게 했고, '
              f"마지막으로 **운전 맥락**(개폐 조작이 있었던 차단기에서 연결상 2단계 이내 설비는 15분간 제외)을 넣어 오경보율을 {pct(ab[5]['FAR_op'])} → "
              f"{pct(ab[6]['FAR_op'])}로 크게 낮췄다.")
    figure(doc, R5 / 'fig5_journey.png', 15.6, '[그림 1] 단계별 운영 임계 탐지 정확도(막대)와 운전 변동 오경보율(선)')

    # III
    h1(doc, 'III. 모델 고도화 — 그래프 편차 신경망과 계통 연결 고정')
    para(doc, '오토인코더는 1,077개 입력을 한꺼번에 압축하므로 "어느 설비가 이상한가"를 설명하기 어렵다. 그래서 **그래프 편차 신경망**[^그래프 편차 신경망]을 도입했다. '
              '이 모델은 센서마다 "관련 있는 이웃 센서들의 최근 값으로 지금 내 값을 예측"하고, 예측이 크게 빗나간 센서를 이상으로 본다. '
              '센서마다 특성 벡터(임베딩[^임베딩])를 학습하고, 이웃 센서 정보를 중요도 가중치(그래프 주의 집중[^주의 집중])로 모아 현재 값을 예측한다. '
              '센서별 예측 오차를 정상 기간 기준으로 맞춘 뒤 가장 큰 5개를 평균한 값이 이상 점수이며, 6분 평균이 경보 기준을 3분 넘게 넘으면 경보를 낸다. '
              '점수를 끌어올린 센서가 곧 원인 후보 설비가 되므로 위치 설명이 자연스럽다.')
    figure(doc, R4 / 'fig_gdn_arch.png', 15.2, '[그림 2] 그래프 편차 신경망의 판정 흐름')
    para(doc, '원 논문 방식은 이웃 관계도 데이터에서 학습한다. 그런데 학습된 이웃을 확인해 보니 실제 계통에서 2단계 이내로 연결된 설비의 비율이 '
              '**3.5%로 무작위로 고른 것과 같았다**. 1,077개 센서에 비해 학습 기간이 짧아, 하루 부하 곡선처럼 우연히 비슷하게 움직이는 다른 계통 센서를 이웃으로 골랐기 때문이다. '
              '그래서 이웃을 **계통 연결 구조로 고정**했다(같은 설비의 다른 측정값 + 바로 위·아래 설비). 전력 균형처럼 실제 전기가 흐르는 길을 따라 예측하게 되어, '
              '판별력은 0.787 → 0.831, 탐지 정확도 0.571 → 0.600, 오경보율 21% → 15%로 모두 좋아졌다. 고정 이웃에 학습 이웃을 섞거나 개폐 상태에 따라 '
              '이웃을 끊는 변형도 시험했지만 오경보가 26%로 늘어 채택하지 않았다.')
    figure(doc, R4 / 'fig_graph.png', 14.0, '[그림 3] 학습한 이웃(왼쪽, 무작위 수준)과 계통 연결로 고정한 이웃(오른쪽)')
    T3 = A['fmcs_types']
    good = [k for k in T3 if T3[k]['gdn'] >= 0.99]
    para(doc, f"이상 유형별로 보면 1차 기초 모델이 거의 못 잡던 계량되지 않는 부하({pct(T3['hidden_load']['base'])} → {pct(T3['hidden_load']['gdn'])}), "
              f"전류 순간 급등({pct(T3['spike_burst']['base'])} → {pct(T3['spike_burst']['gdn'])}), 전력량계 치우침({pct(T3['meter_offset']['base'])} → "
              f"{pct(T3['meter_offset']['gdn'])})을 모두 잡게 되었다. 반면 전압 계기의 1~2% 비율 오차와 변압기 과열은 여전히 놓친다. "
              '변화가 하루 부하 변동보다 작고 느리게 진행되기 때문이며, 같은 모선 형제 설비와의 전압 편차, 부하율로 예측한 온도와 실측 온도의 차이처럼 '
              '이 두 유형에 맞춘 입력을 추가하는 것이 다음 과제다.')

    # IV
    h1(doc, 'IV. 경량화 — 523 KB에서 78 KB로')
    para(doc, '현장 감시 서버는 그래픽 처리 장치가 없는 일반 서버다. 1분마다 전 계통을 판정하고 진단 에이전트와 함께 돌려야 하므로, '
              '다음 세 단계를 차례로 적용하고 단계마다 실제로 학습·측정했다. ① 구조 축소: 은닉 크기 64 → 16, 센서당 이웃 24 → 12개. '
              '② 지식 증류[^지식 증류]: 축소 모델이 실측값과 함께 기준 모델의 예측도 따라 하도록 학습. '
              '③ 저장 형식 축소: 8비트 정수 양자화[^양자화]와, 가중치를 16비트 실수·이웃 번호표를 16비트 정수로 저장하는 방식을 비교.')
    rows = [['구성', '파라미터[^파라미터]', '저장 크기', '1회 판정', '판별력', '탐지 정확도', '오경보율', '원인 설비 적중']]
    nmL = {'GDN-prior': '기준 모델(은닉 64, 이웃 24)', 'GDN-lite': '① 구조 축소(은닉 16, 이웃 12)', 'GDN-lite-KD': '② ① + 지식 증류',
           'GDN-lite-KD-int8': '③ ② + 8비트 정수', 'GDN-lite-KD-fp16': '④ ② + 16비트 저장 (최종)'}
    for m, n_ in nmL.items():
        r = E[m]
        rows.append([n_, f"{r['params']:,}", f"{r['size_kb']:.0f} KB", f"{r['latency_ms']:.2f} ms", f"{r['ROC-AUC']:.3f}", f"{r['F1op']:.3f}",
                     f"{r['FAR_op'] * 100:.1f}%", pct(r['node_top3'])])
    caption(doc, '표 3. 경량화 단계별 크기·속도·성능 (일반 프로세서, 1,077개 입력 1분 1회 판정, 실시간 앱과 같은 채점 방식)')
    tbl(doc, rows, [4.5, 1.6, 1.6, 1.5, 1.3, 1.6, 1.6, 1.9], bold_rows=(5,), align_right_from=1)
    note(doc, '※ 표 3은 실시간 앱과 같은 방식(1분마다 마지막 시점 예측, 이웃 수 제한)으로 다시 채점해 표 2의 기준 모델 수치와 다르다. 같은 표 안의 비교는 같은 조건이다.')
    figure(doc, R5 / 'fig5_lite.png', 15.8, '[그림 4] 경량화 단계별 비교(주황 = 최종 탑재 모델)')
    para(doc, f"최종 구성(④)은 저장 크기가 기준의 {H['size_kb'] / T['size_kb'] * 100:.0f}%, 파라미터 {T['params']:,} → {H['params']:,}개(76% 감소), "
              f"1회 판정 {T['latency_ms']:.2f} → {H['latency_ms']:.2f} ms로 1분 주기 판정 부담이 사실상 없다. 그런데 정확도는 **줄지 않고 올랐다** "
              f"(탐지 정확도 {T['F1op']:.3f} → {H['F1op']:.3f}, 원인 설비 적중 {pct(T['node_top3'])} → {pct(H['node_top3'])}). "
              '1,077개 입력에 비해 정상 학습 기간이 26일뿐이라, 큰 모델은 정상 변동의 세세한 부분까지 외워(과적합) 새로운 정상 변동에도 점수가 튀었고, '
              '작은 모델은 계통 연결이라는 큰 구조만 배워 오히려 일반화가 잘 되었기 때문으로 본다.')
    para(doc, f"지식 증류는 축소만 한 경우보다 탐지 정확도가 조금 낮았지만({S['F1op']:.3f} → {K['F1op']:.3f}) 원인 설비 적중({pct(S['node_top3'])} → "
              f"{pct(K['node_top3'])})과 오경보율({S['FAR_op'] * 100:.1f}% → {K['FAR_op'] * 100:.1f}%)이 좋아졌다. 진단 에이전트가 원인 설비를 설명하는 데 쓰이므로 "
              f"위치 정확도를 우선해 채택했다. 8비트 양자화는 이득이 없었다(크기 {Q8['size_kb']:.0f} KB 그대로, 판정 {Q8['latency_ms']:.2f} ms로 오히려 느려짐). "
              '분석해 보니 저장 공간의 대부분이 가중치가 아니라 이웃 번호표(64비트 정수)였고, 이를 16비트로 바꾼 ④가 정확도 손실 없이 크기를 60% 더 줄였다. '
              '"무엇이 크기를 차지하는지 먼저 재는 것"이 일반적인 양자화보다 효과적이었다.')

    # V
    h1(doc, 'V. 실시간 감시 앱 탑재 후 성능')
    para(doc, '최종 모델을 실시간 감시 앱에 올려 1분마다 판정하게 하고, 같은 앱에서 정상 운전과 이상 상황을 재현해 성능을 다시 측정했다. '
              f"앱은 6개 계통 단선도와 실시간 값, 경보, 이상 점수 추이, 진단 채팅을 보여 주며, 차단기 조작에는 병렬 운전 방지 인터록[^인터록]과 "
              '변압기 과부하 보호(과부하가 오래 지속되면 차단기 자동 개방)가 실제로 동작한다.')
    figure(doc, R5 / 'cap_alarm.png', 16.0, '[그림 5] 실시간 감시 앱: 전류 계기 비율 오차 발생 → 경보 → 진단 에이전트 자동 진단')
    caption(doc, '표 4. 실시간 앱 성능')
    ov = V['rules'].get('overload', {})
    rows = [['항목', '결과', '비고'],
            ['1분 판정 처리 시간', f"{L['step_ms_median']:.0f} ms (모델 추론 {L['infer_ms_median']:.1f} ms)", f"일반 프로세서 {L['cpu_threads']}스레드, 모델 {L['model_kb']:.0f} KB"],
            ['정상 운전 오경보', f"{qq['alarms']}건 ({qq['days']}일)", f"{qq['days']}일, 차단기 개폐 {qq['switch_ops']}회·부하 절체 {qq['operator_transfers']}회 포함"],
            ['이상 탐지율', f"{q['detected']}/{q['n']}건 ({pct(q['recall'])})", '11종(평가 10종 + 통신 두절) × 설비 무작위 4곳(수전 전압 강하는 1곳)'],
            ['발생 → 경보 시간', f"중앙값 {q['delay_median']:.0f}분", '3분 지속 확인 포함'],
            ['원인 설비 적중', f"상위 3개 {pct(q['top3'])} · 연결 2단계 이내 {pct(q['near2'])}", '탐지된 사례 기준'],
            ['진단 에이전트', f"자동 진단 {ag_ok}건 중 원인 설비 정확 {ag_loc}건, 응답 중앙값 {pd.Series([r['sec'] for r in AG if r.get('sec')]).median():.0f}초",
             f'차단기 트립 6건 + 이상 8건 시험(경보 미발생 {len(AG) - ag_ok}건은 진단 대상 아님), 조작 지시 0건'],
            ['운전 규칙', f"병렬 투입 시도 {V['rules']['parallel_attempts']}건 중 {V['rules']['parallel_blocked']}건 차단, 단로기 트립 {V['rules']['dis_trip_blocked']}/{V['rules']['dis_trip_attempts']}건 차단",
             (f"백업 과부하 {ov.get('peak_load_pct', 0):.0f}% → {ov.get('trip_after_min')}분 뒤 보호 동작" if ov.get('trip_after_min') else '')]]
    tbl(doc, rows, [3.4, 6.6, 5.8])
    figure(doc, R5 / 'fig5_field.png', 15.6, '[그림 6] 실시간 앱에서 재현한 이상 유형별 탐지율·원인 설비 적중(왼쪽)과 경보까지 걸린 시간(오른쪽)')
    bt = {r['name']: r for r in q['by_type']}
    full = [n for n, r in bt.items() if r['det'] >= 0.99]
    zero = [n for n, r in bt.items() if r['det'] == 0]
    short = lambda n: n.split('(')[0].strip()
    para(doc, f"이상 유형별로는 {', '.join(short(n) for n in full)}을 모두 잡았고 경보까지 3~5분이 걸렸다. 계량되지 않는 부하·전류 계기 비율 오차는 4건 중 3건을 잡았는데, "
              '비율 오차는 값이 서서히 커지는 이상이라 경보까지 약 16분이 걸렸다. 반면 ' + ', '.join(short(n) for n in zero) + '은 한 건도 잡지 못했다. '
              '전압 계기 오차·변압기 과열은 III장 평가에서도 놓친 유형으로 같은 약점이 그대로 나타났고, 측정값 고착은 값이 평소 수준 근처에 멈추면 예측 오차가 거의 없어 드러나지 않았다. '
              f"원인 설비 적중은 탐지된 사례의 {pct(q['top3'])}(1순위 {pct(q['top1'])})였고, 연결상 2단계 이내까지 넓히면 {pct(q['near2'])}로 경보가 나면 점검할 곳을 정확히 좁혀 주었다.")
    para(doc, f"정상 운전 {qq['days']}일 동안에는 하루 두 번 부하 절체(주 차단기 개방 → 연계 투입 → 1시간 뒤 복귀)를 했는데도 오경보가 {qq['alarms']}건이었다. "
              '검증 과정에서 앱 결함 2건을 찾아 고쳤다. ① "평상 복귀"가 주 차단기를 먼저 닫으려다 병렬 운전 방지 인터록에 막혀 주 차단기가 열린 채 남고 이어서 연계가 열려 '
              '한쪽 계통이 정전되는 문제(고치기 전 하루 2건 오경보의 원인) → 투입 후 개방(무정전 절체) 순서로 수정. ② 통신 두절로 개폐 상태 값이 비면 처리가 중단되는 문제 → 빈 값은 개폐로 보지 않게 수정. '
              f"진단 에이전트는 트립 사례에서 정전 설비 수·상실 부하까지 맞혔고, 백업으로 과부하가 걸린 변압기는 조작 전 미리보기의 예측 부하율({ov['backup'][0]['예상_%']:.0f}%)대로 "
              f"부하가 걸린 뒤 {ov['trip_after_min']}분 만에 보호 동작으로 자동 개방되었다.")

    # VI
    h1(doc, 'VI. 결론과 남은 과제')
    for t in [
        '**데이터 고도화가 모델 교체보다 효과가 컸다.** 전기 법칙(물리식·전력 균형)과 운전 맥락을 입력에 넣은 것만으로 정확도가 4배 이상 올랐다. '
        '현장 지식을 데이터로 옮기는 일이 핵심이다.',
        '**계통 연결 구조를 모델에 직접 넣어야 한다.** 데이터로 학습한 이웃은 무작위 수준이었고, 연결 구조로 고정하자 정확도·오경보·설명 가능성이 함께 좋아졌다.',
        '**작게 만들어도 성능이 유지된다.** 파라미터 76%, 저장 크기 85%를 줄이고도 정확도와 원인 적중이 올라, 일반 서버에서 1분 주기 실시간 감시가 가능하다.',
        '**남은 과제**: 전압 계기 비율 오차·변압기 과열 전용 입력 추가, 시드 반복으로 결과 안정성 확인, 계절 변화에 대비한 월 1회 재학습 절차, '
        '감시 시스템 화면(WinCC OA)에 직접 띄우는 연동.',
    ]:
        bul(doc, t)
    doc.save(out)
    print('saved', out, 'footnotes', NT.n)


if __name__ == '__main__':
    build(ROOT / '최종보고서_모델고도화경량화_성능분석.docx')
