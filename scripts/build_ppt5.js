// #5 최종 발표 자료(약 12쪽): 모델 고도화·경량화 성능 분석 + 현장 적용·검증 결과 분석. 그래프 편차 신경망 자세히.
// 원칙: 약어 금지, 비전공자용 풀어쓰기, 어려운 용어는 슬라이드 아래 각주. 수치는 results/ JSON에서 읽는다.
// 사용: NODE_PATH=<pptxgenjs 설치 폴더>/node_modules node scripts/build_ppt5.js [출력.pptx]
const fs = require('fs');
const path = require('path');
const pptxgen = require('pptxgenjs');

const ROOT = path.resolve(__dirname, '..');
const J = (p) => JSON.parse(fs.readFileSync(path.join(ROOT, p), 'utf8'));
const A = J('results/report3/analysis.json');
const E = J('results/fmcs_v2/lite/eval.json');
const V = J('results/field/validation.json');
const AG = J('results/field/agent_cases.json');
const R4 = path.join(ROOT, 'results/report4'), R5 = path.join(ROOT, 'results/report5');
const OUT = process.argv[2] || path.join(ROOT, '최종발표_이상감지_고도화경량화_현장검증.pptx');
const FONT = process.env.PPT_FONT || '맑은 고딕';

const NAVY = '1B2A4A', INK = '1D2433', MUTE = '5F6B7E', LINE = 'D5DBE5', PALE = 'EEF2F8', ORANGE = 'E8952B', RED = 'C8463D', GREEN = '2E8B57', WHITE = 'FFFFFF';
const pct = (x) => `${Math.round(x * 100)}%`;
const F = A.fmcs, T = E['GDN-prior'], H = E['GDN-lite-KD-fp16'];
const Q = V.cases, QU = V.quiet, L = V.latency;
const agOk = AG.filter((r) => r.answered).length, agLoc = AG.filter((r) => r.loc_hit).length;
const agSec = AG.filter((r) => r.sec).map((r) => r.sec).sort((a, b) => a - b);
const median = (a) => a.length ? (a.length % 2 ? a[(a.length - 1) / 2] : (a[a.length / 2 - 1] + a[a.length / 2]) / 2) : 0;

const pres = new pptxgen();
pres.layout = 'LAYOUT_WIDE';            // 13.33 × 7.5 in
pres.title = '전력 수배전 이상 감지 최종 발표';
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
const W = 13.33;

pres.defineSlideMaster({ title: 'DARK', background: { color: NAVY }, objects: [] });
pres.defineSlideMaster({
  title: 'CONTENT', background: { color: WHITE },
  objects: [{ text: { text: '전력 수배전 이상 감지 · 최종 발표', options: { x: 0.6, y: 7.05, w: 6, h: 0.3, fontSize: 9, color: '9AA3B2', fontFace: FONT } } }],
  slideNumber: { x: 12.3, y: 7.05, w: 0.5, h: 0.3, fontSize: 9, color: '9AA3B2', fontFace: FONT },
});

function header(s, kicker, title, sub) {
  s.addText(kicker, { x: 0.6, y: 0.35, w: 9, h: 0.3, fontSize: 12, bold: true, color: ORANGE, margin: 0, isTextBox: true });
  s.addText(title, { x: 0.6, y: 0.66, w: 12.1, h: 0.62, fontSize: 28, bold: true, color: INK, margin: 0, isTextBox: true });
  if (sub) s.addText(sub, { x: 0.6, y: 1.3, w: 12.1, h: 0.4, fontSize: 14, color: MUTE, margin: 0, isTextBox: true });
}
function foot(s, lines) {   // 각주
  s.addText(lines.map((t, i) => ({ text: t, options: { breakLine: i < lines.length - 1 } })),
    { x: 0.6, y: 6.35, w: 12.1, h: 0.65, fontSize: 10, color: MUTE, valign: 'bottom', margin: 0, paraSpaceAfter: 2, isTextBox: true });
}
function card(s, x, y, w, h, fill = PALE) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill }, rectRadius: 0.08 });
}
function stat(s, x, y, w, big, label, color = NAVY, from) {
  card(s, x, y, w, 1.85);
  if (from) s.addText(from, { x: x + 0.25, y: y + 0.2, w: w - 0.5, h: 0.3, fontSize: 12, color: MUTE, margin: 0, isTextBox: true });
  s.addText(big, { x: x + 0.25, y: y + 0.48, w: w - 0.5, h: 0.75, fontSize: 36, bold: true, color, margin: 0, isTextBox: true });
  s.addText(label, { x: x + 0.25, y: y + 1.25, w: w - 0.5, h: 0.5, fontSize: 13, color: INK, margin: 0, isTextBox: true, valign: 'top' });
}
function img(s, file, x, y, w, h) {   // 비율 유지해 박스 안에 맞춤
  const buf = fs.readFileSync(file);
  const pw = buf.readUInt32BE(16), ph = buf.readUInt32BE(20);
  let ww = w, hh = (w * ph) / pw;
  if (hh > h) { hh = h; ww = (h * pw) / ph; }
  s.addImage({ path: file, altText: path.basename(file, '.png'), x: x + (w - ww) / 2, y: y + (h - hh) / 2, w: ww, h: hh });
}
const bullets = (items, size = 15) => items.map((t, i) => ({ text: t, options: { bullet: { indent: 16 }, breakLine: i < items.length - 1, fontSize: size, color: INK, paraSpaceAfter: 8 } }));

// ---------------------------------------------------------------- 1 표지
let s = pres.addSlide({ masterName: 'DARK' });
s.addShape(pres.shapes.OVAL, { x: 0.75, y: 1.55, w: 0.28, h: 0.28, fill: { color: ORANGE }, line: { color: ORANGE } });
s.addText('산업인공지능 문제해결 프로젝트   최종 발표', { x: 1.2, y: 1.45, w: 9, h: 0.5, fontSize: 18, bold: true, color: ORANGE, margin: 0, isTextBox: true });
s.addText('전력 수배전 계통 이상 감지', { x: 0.75, y: 2.25, w: 11.5, h: 1.1, fontSize: 48, bold: true, color: WHITE, margin: 0, isTextBox: true });
s.addText('모델 고도화·경량화 성능 분석   |   현장 적용 및 검증 결과', { x: 0.75, y: 3.45, w: 11.5, h: 0.6, fontSize: 22, color: 'C9D3E6', margin: 0, isTextBox: true });
s.addText([{ text: '발표자  ', options: { color: '9AA8C2' } }, { text: '정기흔', options: { color: WHITE, bold: true } }],
  { x: 0.75, y: 4.75, w: 6, h: 0.45, fontSize: 18, margin: 0, isTextBox: true });
s.addText('대상: 반도체 공장 154kV 수전 → 6.6kV 배전 → 220V 저압 수배전 설비 (설비 감시 시스템 WinCC OA 기록)', { x: 0.75, y: 5.3, w: 11.5, h: 0.4, fontSize: 13, color: '9AA8C2', margin: 0, isTextBox: true });
s.addNotes('최종 발표. 1차에서 데이터와 기초 모델을 정했고, 2~4차에 걸쳐 데이터와 모델을 고도화하고 경량화했다. 오늘은 그 성능을 정리하고, 실시간 감시 앱에 올려 검증한 결과를 보고한다. 핵심 모델인 그래프 편차 신경망은 자세히 설명한다.');

// ---------------------------------------------------------------- 2 결론 먼저
s = pres.addSlide({ masterName: 'CONTENT' });
header(s, '결론 먼저', `정확도 ${(F.gdn.F1op / F.base.F1op).toFixed(1)}배, 크기 1/7 — 실시간 감시 앱에서 동작 확인`, '같은 평가 기간(12일, 이상 40건) 기준. 1차 기초 모델 대비');
const sx = 0.6, sw = 2.9, gap = 0.17;
stat(s, sx, 1.95, sw, `${F.gdn.F1op.toFixed(3)}`, '운영 임계 탐지 정확도¹', NAVY, `1차 ${F.base.F1op.toFixed(3)} →`);
stat(s, sx + (sw + gap), 1.95, sw, pct(F.gdn.FAR_op), '정상 조작 중 오경보율', NAVY, `1차 ${pct(F.base.FAR_op)} →`);
stat(s, sx + 2 * (sw + gap), 1.95, sw, `${Math.round(H.size_kb)} KB`, '최종 모델 크기 (판정 0.4 ms)', ORANGE, `기준 ${Math.round(T.size_kb)} KB →`);
stat(s, sx + 3 * (sw + gap), 1.95, sw, pct(H.node_top3), '원인 설비 적중(상위 3개)', ORANGE, `기준 ${pct(T.node_top3)} →`);
card(s, 0.6, 4.05, 12.13, 2.1, 'F7F9FC');
s.addText('현장 적용 검증 (실시간 감시 앱에 탑재)', { x: 0.85, y: 4.2, w: 8, h: 0.4, fontSize: 15, bold: true, color: NAVY, margin: 0, isTextBox: true });
s.addText(bullets([
  `이상 ${Q.n}건 재현 → ${Q.detected}건 탐지(${pct(Q.recall)}), 발생부터 경보까지 중앙값 ${Math.round(Q.delay_median)}분, 원인 설비 상위 3 적중 ${pct(Q.top3)}`,
  `정상 운전 ${QU.days}일(부하 절체 ${QU.operator_transfers}회 포함) 오경보 ${QU.alarms}건 · 1분 판정 처리 ${Math.round(L.step_ms_median)} ms`,
  `진단 에이전트: 경보·트립 ${agOk}건 모두 자동 진단, ${agLoc}건 원인 설비 정확, 응답 중앙값 ${Math.round(median(agSec))}초, 차단기 조작 지시 0건`,
], 14), { x: 0.85, y: 4.65, w: 11.7, h: 1.4, margin: 0, valign: 'top', isTextBox: true });
foot(s, ['¹ 탐지 정확도: 놓친 이상과 잘못 울린 경보를 함께 반영한 점수(0~1, 정밀도·재현율의 조화평균). 운영 임계 = 정상 기간 점수 상위 1%로 미리 정한 경보 기준.']);
s.addNotes('결론부터. 탐지 정확도는 0.135에서 0.600으로 약 4.5배, 정상 조작에도 울리던 오경보는 85%에서 15%로 줄었다. 모델은 523KB에서 78KB로 줄였는데 정확도와 원인 설비 적중은 오히려 올랐다. 이 모델을 실시간 감시 앱에 올려 이상을 재현해 검증했다.');

// ---------------------------------------------------------------- 3 대상·데이터
s = pres.addSlide({ masterName: 'CONTENT' });
header(s, '대상 설비와 데이터', '277개 설비가 연결된 수배전 계통, 1분마다 1,077개 값', null);
const lv = [['154kV 수전', '한국전력에서 받는 전기', 'GCB'], ['주 변압기', '154kV → 6.6kV, 계통마다 2대', 'BTR'], ['6.6kV 배전선 차단기', '공장 안 배전', 'VCB'], ['저압 변압기', '6.6kV → 220V', 'LTR'], ['220V 차단기 → 생산 설비', '부하', 'ACB']];
lv.forEach((r, i) => {
  const y = 1.65 + i * 0.86;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y, w: 2.9, h: 0.62, fill: { color: i % 2 ? PALE : 'DCE4F2' }, line: { color: 'B9C6DD' }, rectRadius: 0.06 });
  s.addText(r[0], { x: 0.6, y, w: 2.9, h: 0.62, fontSize: 14, bold: true, color: NAVY, align: 'center', valign: 'middle', margin: 0, isTextBox: true });
  s.addText(r[1], { x: 3.65, y, w: 2.6, h: 0.62, fontSize: 12, color: MUTE, valign: 'middle', margin: 0, isTextBox: true });
  if (i < 4) s.addShape(pres.shapes.LINE, { x: 2.05, y: y + 0.62, w: 0, h: 0.24, line: { color: RED, width: 2, endArrowType: 'triangle' } });
});
s.addText('6개 계통 · 설비 277개 · 연결 317개 · 계통마다 예비 연계 경로(평소 개방)', { x: 0.6, y: 5.82, w: 5.9, h: 0.4, fontSize: 12, color: INK, margin: 0, isTextBox: true });
card(s, 6.7, 1.65, 6.03, 4.4);
s.addText('입력 데이터', { x: 6.95, y: 1.8, w: 5.5, h: 0.4, fontSize: 16, bold: true, color: NAVY, margin: 0, isTextBox: true });
s.addText(bullets([
  '설비 감시 시스템²의 3초 기록 → 1분 평균',
  '차단기별 유효전력·전압·전류·역률³, 변압기 온도·부하율·탭 위치, 개폐 상태',
  '+ 전기 법칙으로 계산한 값(물리식·전력 균형 잔차) = 1,077개',
  '42일: 학습 26일 · 경보 기준 4일 · 평가 12일',
  '평가 기간 이상 10종 40건 + 정상 운전 조작(계획 정비, 부하 절체)',
  '정상 기록만으로 학습(이상 표시 불필요)',
], 14), { x: 6.95, y: 2.3, w: 5.6, h: 3.6, margin: 0, valign: 'top', isTextBox: true });
foot(s, ['² 설비 감시 시스템: 전기 설비의 값과 상태를 수 초마다 모아 보여 주고 기록하는 시스템(현장 제품 WinCC OA).',
  '³ 역률: 공급된 전력 중 실제 일에 쓰인 비율(0~1). 차단기 = 전기 길을 열고 닫는 대형 스위치, 변압기 = 전압을 바꾸는 설비.']);
s.addNotes('대상은 154kV를 받아 6.6kV, 220V로 낮춰 생산 설비에 보내는 수배전 계통이다. 감시 시스템의 3초 기록을 1분으로 모으고, 전기 법칙으로 계산한 값을 더해 1분마다 1,077개 값을 만든다. 정상 기록만으로 학습하는 방식이라 현장 이상 사례가 적어도 쓸 수 있다.');

// ---------------------------------------------------------------- 4 그래프 편차 신경망 ① 아이디어
s = pres.addSlide({ masterName: 'CONTENT' });
header(s, '핵심 모델 ① 그래프 편차 신경망⁴ — 아이디어', '"이웃이 아는 내 값"과 실제 값이 다르면 이상', null);
// 개념도: 가운데 대상 센서, 주변 이웃
const cx = 3.75, cy = 3.85;
const nb = [['6.6kV 주 차단기\n전력', 0, -1.55], ['배전선 A1\n전력', -2.3, 0], ['배전선 A3\n전력', 2.3, 0], ['저압 변압기 A2\n부하율', -1.3, 1.6], ['220V 차단기 A2\n전력', 1.3, 1.6]];
nb.forEach(([t, dx, dy]) => {
  s.addShape(pres.shapes.LINE, { x: Math.min(cx, cx + dx), y: Math.min(cy, cy + dy), w: Math.abs(dx), h: Math.abs(dy), flipH: (dx < 0) !== (dy < 0), line: { color: '9FB0CF', width: 2 } });
});
nb.forEach(([t, dx, dy]) => {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: cx + dx - 0.85, y: cy + dy - 0.38, w: 1.7, h: 0.76, fill: { color: PALE }, line: { color: '9FB0CF' }, rectRadius: 0.08 });
  s.addText(t, { x: cx + dx - 0.85, y: cy + dy - 0.38, w: 1.7, h: 0.76, fontSize: 11, color: INK, align: 'center', valign: 'middle', margin: 0, isTextBox: true });
});
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: cx - 1.0, y: cy - 0.45, w: 2.0, h: 0.9, fill: { color: 'FFF1DC' }, line: { color: ORANGE, width: 2 }, rectRadius: 0.08 });
s.addText('배전선 A2 전력\n(판정 대상)', { x: cx - 1.0, y: cy - 0.45, w: 2.0, h: 0.9, fontSize: 13, bold: true, color: INK, align: 'center', valign: 'middle', margin: 0, isTextBox: true });
s.addText('이웃 = 계통상 바로 위·아래·옆 설비', { x: 0.6, y: 5.85, w: 5.5, h: 0.35, fontSize: 12, color: MUTE, align: 'center', margin: 0, isTextBox: true });
// 오른쪽 단계
const steps = [['1', '예측', '이웃 센서들의 최근 15분 값으로 "지금 A2 전력은 이 정도여야 한다"를 예측'],
  ['2', '비교', '예측과 실제의 차이(편차)를 센서별로 계산 — 평소 오차 크기로 나눠 맞춤'],
  ['3', '판정', '가장 크게 빗나간 센서 5개의 평균 = 이상 점수, 기준을 3분 넘게 넘으면 경보'],
  ['4', '설명', '점수를 끌어올린 센서 = 원인 후보 설비 → 진단 에이전트에 전달']];
steps.forEach(([n, h, t], i) => {
  const y = 1.75 + i * 1.08;
  s.addShape(pres.shapes.OVAL, { x: 7.0, y, w: 0.55, h: 0.55, fill: { color: NAVY }, line: { color: NAVY } });
  s.addText(n, { x: 7.0, y, w: 0.55, h: 0.55, fontSize: 16, bold: true, color: WHITE, align: 'center', valign: 'middle', margin: 0, isTextBox: true });
  s.addText(h, { x: 7.75, y: y - 0.04, w: 5, h: 0.35, fontSize: 16, bold: true, color: NAVY, margin: 0, isTextBox: true });
  s.addText(t, { x: 7.75, y: y + 0.32, w: 5.0, h: 0.6, fontSize: 13, color: INK, margin: 0, valign: 'top', isTextBox: true });
});
foot(s, ['⁴ 그래프 편차 신경망(Graph Deviation Network): 2021년 미국 인공지능 학회(AAAI) 발표. 센서 관계를 그래프(점·선)로 두고, 각 센서를 이웃으로 예측해 그 편차로 이상을 찾는 방법.',
  '  예) 배전선 A2 전력은 바로 아래 220V 차단기 전력의 합과 같아야 한다 → 계량 오류가 생기면 이웃이 예측한 값과 어긋난다.']);
s.addNotes('그래프 편차 신경망의 아이디어는 간단하다. 각 센서 값을 관련 있는 이웃 센서들로 예측하고, 예측과 실제가 크게 다르면 이상으로 본다. 예를 들어 배전선 A2 전력은 그 아래 220V 차단기들의 전력 합과 거의 같아야 한다. 계량기가 틀어지면 이웃이 예측한 값과 실제 값이 어긋난다. 부하가 늘어서 같이 오르는 정상 변동은 이웃도 함께 오르니 편차가 작다. 이것이 오토인코더보다 정상 변동에 강하고, 어느 센서가 이상한지 바로 알려 주는 이유다.');

// ---------------------------------------------------------------- 5 ② 구조
s = pres.addSlide({ masterName: 'CONTENT' });
header(s, '핵심 모델 ② 그래프 편차 신경망의 내부 구조', '센서 특성 → 이웃 고르기 → 중요도로 모으기 → 예측', null);
img(s, path.join(R4, 'fig_gdn_arch.png'), 0.6, 1.5, 7.4, 3.3);
const parts = [['센서 임베딩⁵', '센서마다 "어떤 센서인가"를 숫자 묶음(벡터)으로 학습. 비슷하게 움직이는 센서는 비슷한 벡터'],
  ['이웃 그래프', '센서마다 정보를 받을 이웃을 정함. 원 논문은 임베딩이 비슷한 상위 k개 → 본 과제는 계통 연결로 고정(다음 장)'],
  ['그래프 주의 집중⁶', '이웃마다 "지금 얼마나 중요한가" 가중치를 계산해 가중 평균. 가중치를 보면 판단 근거를 알 수 있음'],
  ['예측·점수', '모은 정보 × 내 임베딩 → 현재 값 예측. 오차를 평소 크기로 나눔 → 상위 5개 평균 → 6분 평균']];
parts.forEach(([h, t], i) => {
  const y = 1.5 + i * 1.18;
  card(s, 8.3, y, 4.43, 1.05);
  s.addText(h, { x: 8.5, y: y + 0.1, w: 4.1, h: 0.32, fontSize: 14, bold: true, color: NAVY, margin: 0, isTextBox: true });
  s.addText(t, { x: 8.5, y: y + 0.42, w: 4.1, h: 0.6, fontSize: 11.5, color: INK, margin: 0, valign: 'top', isTextBox: true });
});
card(s, 0.6, 5.0, 7.4, 1.2, 'FFF6E8');
s.addText([{ text: '왜 이 모델인가  ', options: { bold: true, color: 'B06A00' } },
  { text: '오토인코더는 1,077개 값을 통째로 압축해 "어디가 이상한지" 말하기 어렵다. 그래프 편차 신경망은 센서마다 점수가 나오므로 원인 설비를 바로 가리키고, 진단 에이전트가 그 설비를 근거로 설명할 수 있다.', options: { color: INK } }],
  { x: 0.8, y: 5.08, w: 7.0, h: 1.05, fontSize: 13, margin: 0, valign: 'middle', isTextBox: true });
foot(s, ['⁵ 임베딩: 각 센서의 특성을 학습으로 얻은 숫자 묶음(벡터)으로 나타낸 것.   ⁶ 주의 집중(어텐션): 여러 이웃 정보 중 중요한 것에 더 큰 가중치를 주어 모으는 연산.',
  '  입력 = 최근 15분 × 1,077개 값. 경보 = 이상 점수(6분 평균)가 정상 기간 상위 1% 값을 3분 넘게 초과.']);
s.addNotes('구조는 네 부분이다. 첫째, 센서마다 특성 벡터인 임베딩을 학습한다. 둘째, 각 센서가 정보를 받을 이웃을 정한다. 셋째, 이웃들의 최근 값을 주의 집중으로 중요도에 따라 모은다. 넷째, 모은 정보와 자기 임베딩으로 현재 값을 예측한다. 예측 오차를 평소 크기로 나누고, 가장 큰 5개를 평균해 6분 평균한 것이 이상 점수다. 센서마다 점수가 나오니 원인 설비를 바로 가리킬 수 있다.');

// ---------------------------------------------------------------- 6 ③ 계통 연결 고정
s = pres.addSlide({ masterName: 'CONTENT' });
header(s, '핵심 모델 ③ 이웃을 계통 연결로 고정', '데이터로 배운 이웃은 무작위 수준 → 전기가 흐르는 길로 고정', null);
img(s, path.join(R4, 'fig_graph.png'), 0.6, 1.5, 7.6, 3.4);
stat(s, 8.55, 1.5, 4.18, '3.5%', '학습한 이웃 중 실제 계통 2단계 이내 비율 (무작위로 골라도 3.5%)', RED);
const vrows = [['이웃 구성', '판별력⁷', '탐지 정확도', '오경보율'],
  ['데이터로 학습(원 논문)', '0.787', '0.571', '21%'],
  ['계통 연결 고정 (채택)', '0.831', '0.600', '15%'],
  ['고정 + 학습 혼합', '0.827', '0.594', '26%'],
  ['개폐 상태 따라 끊기', '0.819', '0.604', '26%']];
s.addTable(vrows.map((r, i) => r.map((c, j) => ({ text: c, options: { bold: i === 0 || i === 2, color: i === 2 ? NAVY : INK, fill: { color: i === 0 ? 'DCE4F2' : i === 2 ? 'FFF1DC' : WHITE }, align: j ? 'center' : 'left' } }))),
  { x: 8.55, y: 3.55, w: 4.18, colW: [1.62, 0.78, 0.98, 0.8], fontSize: 10.5, border: { type: 'solid', color: LINE, pt: 0.75 }, rowH: 0.36, fontFace: FONT });
s.addText(bullets(['학습 기간(26일)에 비해 센서가 많아, 하루 부하 곡선처럼 우연히 비슷한 다른 계통 센서를 이웃으로 골랐다',
  '같은 설비의 다른 측정값 + 바로 위·아래 설비로 고정 → 전력 균형 같은 실제 전기 관계로 예측'], 13),
  { x: 0.6, y: 5.05, w: 7.6, h: 1.2, margin: 0, valign: 'top', isTextBox: true });
foot(s, ['⁷ 판별력: 경보 기준을 어디에 두든 이상 시점 점수가 정상보다 높은 정도(0.5 = 무작위, 1 = 완벽). 탐지 정확도·오경보율은 운영 임계 기준.']);
s.addNotes('원 논문은 이웃도 데이터에서 배운다. 그런데 배운 이웃을 확인해 보니 실제 계통으로 가까운 설비 비율이 3.5%로 무작위와 같았다. 데이터가 짧아 우연히 비슷하게 움직이는 다른 계통 센서를 골랐기 때문이다. 그래서 이웃을 계통 연결로 고정했고, 판별력, 정확도, 오경보가 모두 좋아졌다. 혼합하거나 개폐 상태에 따라 끊는 변형은 오경보가 늘어 채택하지 않았다.');

// ---------------------------------------------------------------- 7 ④ 점수 사례
s = pres.addSlide({ masterName: 'CONTENT' });
header(s, '핵심 모델 ④ 이상 점수는 이렇게 움직인다', '이상 구간에서만 기준선을 넘고, 점수를 올린 센서가 원인을 가리킨다', '감시 앱에서 재현한 사례 · 이상 점수(로그 눈금) · 빨간 점선 = 경보 기준, 주황 구간 = 이상 발생 구간');
img(s, path.join(R5, 'fig5_trace.png'), 0.6, 1.85, 12.13, 3.2);
const rules = [['상위 5개 평균', '센서 하나가 튀는 것보다 여러 센서가 함께 어긋날 때 크게 반응'], ['6분 평균 + 3분 지속', '순간 잡음으로 울리는 경보를 막음'], ['운전 맥락 제외', '차단기를 조작한 곳 주변 설비는 15분간 판정에서 뺌 → 정상 조작 오경보 방지']];
rules.forEach(([h, t], i) => {
  const x = 0.6 + i * 4.1;
  card(s, x, 5.2, 3.93, 1.05);
  s.addText(h, { x: x + 0.2, y: 5.28, w: 3.6, h: 0.32, fontSize: 14, bold: true, color: NAVY, margin: 0, isTextBox: true });
  s.addText(t, { x: x + 0.2, y: 5.6, w: 3.6, h: 0.6, fontSize: 11.5, color: INK, margin: 0, valign: 'top', isTextBox: true });
});
s.addNotes('실제 점수 사례다. 평소에는 10 안팎이다가 이상이 시작되면 수십에서 수천 배로 뛰어 경보 기준을 넘고, 이상이 끝나면 내려온다. 순간 잡음을 막으려고 상위 5개 평균, 6분 평균, 3분 지속 조건을 두었고, 차단기를 조작한 곳 주변은 15분간 판정에서 빼서 정상 조작으로 인한 오경보를 막는다.');

// ---------------------------------------------------------------- 8 고도화 성능
s = pres.addSlide({ masterName: 'CONTENT' });
header(s, '모델 고도화 성능 분석', '정확도 향상의 대부분은 "전기 법칙을 데이터로 넣은 것"에서 나왔다', '한 단계씩 누적해 같은 평가 12일로 측정 (운영 임계 탐지 정확도)');
const ab = A.ablation;
const labs = ['1차 기초', '+시간 창', '+정규화', '+물리식 잔차', '+전력 균형 잔차', '+강건 정규화', '+운전 맥락', '그래프 편차 신경망'];
const vals = ab.slice(0, 7).map((r) => +r.F1op.toFixed(3)).concat([+F.gdn.F1op.toFixed(3)]);
img(s, path.join(R5, 'fig5_journey.png'), 0.6, 1.85, 8.1, 4.3);
const ins = [['데이터 고도화 ×3', `물리식 잔차⁸ + 전력 균형 잔차⁹로 ${ab[2].F1op.toFixed(3)} → ${ab[4].F1op.toFixed(3)}. 부하 변동은 상쇄되고 계량 이상만 드러남`],
  ['운전 맥락', `차단기 조작 주변을 잠시 제외해 오경보율 ${pct(ab[5].FAR_op)} → ${pct(ab[6].FAR_op)}`],
  ['모델 고도화', `그래프 편차 신경망 + 계통 고정으로 ${F.gdn.F1op.toFixed(3)}, 오경보 ${pct(F.gdn.FAR_op)}, 원인 설비 설명 가능`],
  ['아직 못 잡는 것', '전압 계기 1~2% 비율 오차, 변압기 과열 → 전용 입력 추가 예정']];
ins.forEach(([h, t], i) => {
  const y = 1.8 + i * 1.12;
  card(s, 8.95, y, 3.78, 1.0, i === 3 ? 'FBEDEC' : PALE);
  s.addText(h, { x: 9.12, y: y + 0.08, w: 3.5, h: 0.3, fontSize: 13, bold: true, color: i === 3 ? RED : NAVY, margin: 0, isTextBox: true });
  s.addText(t, { x: 9.12, y: y + 0.38, w: 3.5, h: 0.6, fontSize: 10.5, color: INK, margin: 0, valign: 'top', isTextBox: true });
});
foot(s, ['⁸ 물리식 잔차: 전기 법칙상 맞아야 하는 값의 어긋남(예: 유효전력과 √3×전압×전류×역률의 차이).',
  '⁹ 전력 균형 잔차: 상위 차단기 전력 − 하위 차단기 전력 합(들어온 전기 = 나간 전기, 키르히호프 전류 법칙).']);
s.addNotes('단계별 효과다. 시간 창이나 정규화만으로는 오르지 않았고, 전기 법칙으로 만든 입력을 넣자 3배가 되었다. 부하 변동은 상위와 하위가 같이 움직여 상쇄되고, 계량 이상만 드러나기 때문이다. 운전 맥락을 넣어 오경보를 크게 줄였고, 그래프 편차 신경망으로 마무리했다. 전압 계기의 작은 비율 오차와 변압기 과열은 아직 못 잡아 다음 과제로 남겼다.');

// ---------------------------------------------------------------- 9 경량화
s = pres.addSlide({ masterName: 'CONTENT' });
header(s, '경량화 성능 분석', '크기 85% 줄였는데 정확도·원인 적중은 올랐다', '일반 프로세서(그래픽 장치 없음), 1,077개 입력을 1분 1회 판정');
const lr = [['구성', '크기', '1회 판정', '탐지 정확도', '원인 적중'],
  ...[['GDN-prior', '기준 (은닉 64, 이웃 24)'], ['GDN-lite', '① 구조 축소 (은닉 16, 이웃 12)'], ['GDN-lite-KD', '② ① + 지식 증류¹⁰'], ['GDN-lite-KD-int8', '③ ② + 8비트 정수 양자화¹¹'], ['GDN-lite-KD-fp16', '④ ② + 16비트 저장 (최종)']]
    .map(([k, n]) => [n, `${Math.round(E[k].size_kb)} KB`, `${E[k].latency_ms.toFixed(2)} ms`, E[k].F1op.toFixed(3), pct(E[k].node_top3)])];
s.addTable(lr.map((r, i) => r.map((c, j) => ({ text: c, options: { bold: i === 0 || i === 5, color: i === 5 ? 'A35F00' : INK, fill: { color: i === 0 ? 'DCE4F2' : i === 5 ? 'FFF1DC' : WHITE }, align: j ? 'center' : 'left' } }))),
  { x: 0.6, y: 1.85, w: 7.6, colW: [3.2, 1.0, 1.1, 1.2, 1.1], fontSize: 12, border: { type: 'solid', color: LINE, pt: 0.75 }, rowH: 0.46, fontFace: FONT });
stat(s, 8.55, 1.85, 2.0, '−85%', '저장 크기', ORANGE);
stat(s, 10.73, 1.85, 2.0, `×${(T.latency_ms / H.latency_ms).toFixed(1)}`, '판정 속도', ORANGE);
s.addText(bullets([
  `작은 모델이 더 정확: 학습 26일에 비해 큰 모델은 정상 변동까지 외움(과적합) → 작은 모델은 계통 구조만 배워 일반화 (${T.F1op.toFixed(3)} → ${H.F1op.toFixed(3)})`,
  '지식 증류: 정확도는 조금 낮아도 원인 적중·오경보가 좋아져 진단용으로 채택',
  '8비트 양자화는 이득 없음 → 크기를 재 보니 대부분이 가중치가 아닌 "이웃 번호표" → 16비트로 바꿔 60% 추가 감소',
], 13), { x: 8.55, y: 3.9, w: 4.18, h: 2.4, margin: 0, valign: 'top', isTextBox: true });
s.addText('※ 이 표는 실시간 앱과 같은 판정 방식으로 다시 채점해 앞 장의 수치와 기준이 다름(같은 표 안 비교는 같은 조건)', { x: 0.6, y: 4.85, w: 7.6, h: 0.5, fontSize: 10.5, color: MUTE, margin: 0, isTextBox: true });
foot(s, ['¹⁰ 지식 증류: 큰 모델(교사)의 예측을 작은 모델(학생)이 따라 하도록 학습시키는 경량화 방법.',
  '¹¹ 양자화: 신경망의 숫자를 32비트 실수 대신 8비트 정수처럼 적은 비트로 저장해 크기·계산을 줄이는 방법.']);
s.addNotes('경량화는 구조 축소, 지식 증류, 저장 형식 축소 순서로 했다. 최종 모델은 78KB, 판정 0.43ms로 일반 서버에서 부담이 없다. 흥미로운 점은 작은 모델이 더 정확했다는 것이다. 데이터에 비해 큰 모델이 정상 변동까지 외웠기 때문이다. 8비트 양자화는 효과가 없었는데, 크기를 재 보니 대부분이 이웃 번호표였다. 이를 16비트로 줄여 60%를 더 줄였다.');

// ---------------------------------------------------------------- 10 현장 적용 구성
s = pres.addSlide({ masterName: 'CONTENT' });
header(s, '현장 적용 — 실시간 감시 앱 + 진단 에이전트', '경량 모델이 1분마다 판정, 경보가 나면 에이전트가 원인 설명', null);
img(s, path.join(R5, 'cap_alarm.png'), 0.6, 1.45, 7.7, 4.4);
s.addText('실시간 감시 앱 화면: 단선 계통도 · 실시간 값 · 경보(빨간 테두리) · 진단 채팅', { x: 0.6, y: 5.9, w: 7.7, h: 0.35, fontSize: 11, color: MUTE, margin: 0, isTextBox: true });
const comp = [['경량 모델', '78 KB, 1분마다 1,077개 값 판정, 경보 3분 지속 시 자동 진단 요청'],
  ['진단 에이전트¹²', '읽기 전용 조회 도구 10종(경보·개폐 기록·추이·운전 규칙 등)을 스스로 호출해 판정·위치·근거·확인 권고 작성'],
  ['운전 규칙', '병렬 운전 방지 인터록¹³, 변압기 과부하 보호, 백업 부하율 예측 — 조작 전 미리보기'],
  ['안전 원칙', '에이전트는 감시·진단만, 차단기 조작은 운영자. 로그인·권한 분리']];
comp.forEach(([h, t], i) => {
  const y = 1.45 + i * 1.1;
  card(s, 8.55, y, 4.18, 1.0);
  s.addText(h, { x: 8.72, y: y + 0.08, w: 3.9, h: 0.3, fontSize: 13, bold: true, color: NAVY, margin: 0, isTextBox: true });
  s.addText(t, { x: 8.72, y: y + 0.38, w: 3.9, h: 0.6, fontSize: 10.5, color: INK, margin: 0, valign: 'top', isTextBox: true });
});
foot(s, ['¹² 진단 에이전트: 대규모 언어 모델(Google Gemini)이 정해진 조회 도구를 스스로 골라 호출하고, 그 결과를 근거로 진단문을 쓰는 프로그램.',
  '¹³ 인터록: 위험한 조작을 장치가 자동으로 막는 안전 규칙(예: 두 변압기가 각각 공급 중인 구간을 잇는 투입 금지).']);
s.addNotes('현장 적용 구성이다. 감시 시스템 값을 받아 경량 모델이 1분마다 판정하고, 경보가 3분 이어지면 진단 에이전트가 자동으로 조회 도구를 불러 원인 설비와 영향 범위를 채팅으로 설명한다. 차단기 조작에는 실제 운전 규칙이 적용된다. 에이전트는 감시와 진단만 하고 조작은 운영자가 한다.');

// ---------------------------------------------------------------- 11 현장 검증 ① 이상 감지
s = pres.addSlide({ masterName: 'CONTENT' });
header(s, '현장 검증 결과 ① 이상 감지', `이상 ${Q.n}건 중 ${Q.detected}건 탐지, 정상 운전 3일 오경보 ${QU.alarms}건`, '감시 앱에 탑재한 최종 모델로 이상 11종을 설비 무작위 4곳씩 재현 + 부하 절체 포함 정상 운전 3일');
const byType = {};
Q.by_type.forEach((r) => { byType[r.name] = r; });
const tnames = Q.by_type.slice().sort((a, b) => a.det - b.det);
img(s, path.join(R5, 'fig5_field.png'), 0.6, 1.8, 7.5, 4.5);
stat(s, 8.4, 1.8, 2.1, pct(Q.recall), '이상 탐지율', NAVY);
stat(s, 10.6, 1.8, 2.13, `${Math.round(Q.delay_median)}분`, '경보까지 (중앙값)', NAVY);
stat(s, 8.4, 3.8, 2.1, pct(Q.top3), '원인 설비 적중', ORANGE);
stat(s, 10.6, 3.8, 2.13, `${QU.alarms}건`, `오경보 (정상 ${QU.days}일)`, ORANGE);
s.addText(`1분 처리 ${Math.round(L.step_ms_median)} ms(모델 추론 ${L.infer_ms_median.toFixed(1)} ms) · 원인 설비 연결 2단계 이내 ${pct(Q.near2)}`, { x: 8.4, y: 5.8, w: 4.33, h: 0.5, fontSize: 11, color: MUTE, margin: 0, isTextBox: true });
s.addNotes(`최종 모델을 감시 앱에 올려 11종 이상을 설비 4곳씩 재현했다. ${Q.n}건 중 ${Q.detected}건을 탐지했고, 경보까지 중앙값 ${Math.round(Q.delay_median)}분, 탐지된 사례의 ${pct(Q.top3)}에서 원인 설비가 상위 3개 안에 들었다. 전류 급등·역률 반전·전력량계 치우침은 모두 잡았고, 전압 계기 비율 오차·변압기 과열·측정값 고착은 놓쳤다. 정상 운전 ${QU.days}일 동안 부하 절체를 ${QU.operator_transfers}번 했는데 오경보는 ${QU.alarms}건이었다. 검증 중 평상 복귀 순서 결함을 찾아 고쳤다.`);

// ---------------------------------------------------------------- 12 현장 검증 ② 진단 에이전트·운전 규칙 + 결론
s = pres.addSlide({ masterName: 'CONTENT' });
header(s, '현장 검증 결과 ② 진단 에이전트와 운전 규칙', `자동 진단 ${agOk}건 중 ${agLoc}건 원인 설비 정확, 조작 지시 0건`, null);
img(s, path.join(R5, 'cap_trip.png'), 0.6, 1.45, 6.6, 3.8);
s.addText('배전선 차단기 트립 → 수 초 만에 위치·정전 범위·상실 부하 진단', { x: 0.6, y: 5.3, w: 6.6, h: 0.35, fontSize: 11, color: MUTE, margin: 0, isTextBox: true });
const ov = V.rules.overload || {};
const ar = [['검증 항목', '결과'],
  ['차단기 트립 진단', `${AG.filter((r) => r.case === 'trip' && r.loc_hit).length}/${AG.filter((r) => r.case === 'trip').length}건 위치·정전 범위 정확`],
  ['이상 경보 진단', `${AG.filter((r) => r.case !== 'trip' && r.loc_hit).length}/${AG.filter((r) => r.case !== 'trip' && r.answered).length}건 원인 설비 정확 (경보 미발생 ${AG.filter((r) => r.case !== 'trip' && !r.answered).length}건 제외)`],
  ['응답 시간', `중앙값 ${Math.round(median(agSec))}초 (최대 ${Math.round(agSec[agSec.length - 1] || 0)}초)`],
  ['병렬 투입 차단', `${V.rules.parallel_blocked}/${V.rules.parallel_attempts}건 인터록 동작`],
  ['단로기¹⁴ 트립 차단', `${V.rules.dis_trip_blocked}/${V.rules.dis_trip_attempts}건`],
  ['백업 과부하 보호', ov.trip_after_min ? `부하율 ${Math.round(ov.peak_load_pct)}% → ${ov.trip_after_min}분 뒤 자동 개방` : '—']];
s.addTable(ar.map((r, i) => r.map((c, j) => ({ text: c, options: { bold: i === 0 || j === 0, color: INK, fill: { color: i === 0 ? 'DCE4F2' : WHITE } } }))),
  { x: 7.5, y: 1.45, w: 5.23, colW: [1.95, 3.28], fontSize: 12, border: { type: 'solid', color: LINE, pt: 0.75 }, rowH: 0.48, fontFace: FONT });
card(s, 7.5, 5.0, 5.23, 1.25, 'FFF6E8');
s.addText([{ text: '결론  ', options: { bold: true, color: 'B06A00' } },
  { text: '전기 법칙과 계통 연결을 데이터·모델에 넣고 작게 만들어, 일반 서버에서 1분마다 판정하고 원인까지 설명하는 감시 체계를 완성했다. 다음: 전압 계기·과열 전용 입력, 월 1회 재학습, WinCC OA 화면 연동.', options: { color: INK } }],
  { x: 7.68, y: 5.06, w: 4.9, h: 1.13, fontSize: 11.5, margin: 0, valign: 'middle', isTextBox: true });
foot(s, ['¹⁴ 단로기: 전기가 흐르지 않을 때만 여닫는 분리용 개폐기. 보호 장치가 없어 자동으로 열리지(트립) 않는다. 트립 = 보호 장치 명령으로 차단기가 자동으로 열리는 것.']);
s.addNotes(`차단기 트립 6건과 이상 주입 8건을 시험했고, 경보가 난 ${agOk}건 모두 자동으로 진단했다. ${agLoc}건에서 원인 설비를 정확히 짚었고, 트립 사례에서는 정전된 설비 수와 상실 부하까지 맞혔다. 응답은 중앙값 ${Math.round(median(agSec))}초. 차단기를 조작하라는 지시는 한 번도 하지 않았다. 운전 규칙도 시험해 병렬 투입은 모두 막았고, 백업으로 과부하가 걸린 변압기는 보호 곡선대로 자동 개방되었다.`);

pres.writeFile({ fileName: OUT }).then((f) => console.log('saved', f));
