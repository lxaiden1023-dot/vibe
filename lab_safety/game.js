{
const $ = id => document.getElementById(id);
const rand = (a, b) => a + Math.random() * (b - a);
const pick = a => a[Math.floor(Math.random() * a.length)];
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const shuffle = a => { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;

/* ───────── 안전수칙 데이터: 위험을 추가하려면 여기에 넣고 pose()에 동작을 더하면 된다 ───────── */
const HAZARDS = {
  goggles: { ttl: 18, say: ['아 답답해', '김 서려서 안 보여'], see: '보안경을 이마에 올린 채 실험하고 있다.',
    right: '보안경을 다시 쓰게 한다',
    wrong: [['실눈을 뜨고 하라고 한다', '실눈 떠도 튀는 약품은 못 막는다'], ['금방 끝나니 그냥 둔다', '사고도 금방 난다'], ['한 걸음 떨어져서 하게 한다', '한 걸음쯤은 약품도 튄다']],
    rule: '실험이 끝날 때까지 보안경을 벗지 않는다.', why: '약품이나 유리 조각이 눈에 튈 수 있다.', accident: '눈에 약품이 튀었다' },
  tube: { ttl: 14, say: ['야 이거 봐 봐', '끓는다 끓는다'], see: '끓는 시험관 입구가 옆 친구를 향하고 있다.',
    right: '사람이 없는 쪽으로 돌린다',
    wrong: [['입구를 손가락으로 막는다', '막으면 압력이 차서 더 위험하다'], ['입구를 들여다본다', '얼굴에 튄다'], ['불을 키워 빨리 끝낸다', '세게 끓으면 확 튀어나온다']],
    rule: '가열하는 시험관 입구는 사람이 없는 쪽으로 둔다.', why: '갑자기 끓어오르면 뜨거운 액체가 입구로 튀어나온다.', accident: '끓던 액체가 튀었다' },
  lamp: { ttl: 12, say: ['후우우', '왜 안 꺼지지'], see: '알코올램프를 입으로 불어 끄려고 한다.',
    right: '옆에서 뚜껑을 덮어 끈다',
    wrong: [['한 번에 세게 불게 한다', '불꽃이 번지거나 램프 안으로 들어갈 수 있다'], ['램프를 흔들어 끈다', '알코올이 쏟아지면 불바다가 된다'], ['다 탈 때까지 둔다', '켜 둔 불은 언제든 옮겨붙는다']],
    rule: '알코올램프는 입으로 불지 않고 뚜껑을 덮어 끈다.', why: '불꽃이 번지거나 램프 안의 알코올에 불이 붙을 수 있다.', accident: '책상에 불이 붙었다' },
  chem: { ttl: 11, say: ['앗 따가', '손에 묻었어!'], see: '손에 약품이 튀었다.',
    right: '세척대로 데려가 물로 씻긴다',
    wrong: [['휴지로 닦고 계속한다', '닦기만 하면 피부에 약품이 남는다'], ['다른 약품으로 중화한다', '중화할 때 나는 열에 또 다친다'], ['장갑을 끼워 준다', '약품이 장갑 안에 갇힌다']],
    rule: '피부에 약품이 묻으면 바로 흐르는 물에 충분히 씻는다.', why: '오래 닿아 있을수록 많이 다친다. 씻고 나서 선생님께 알린다.', accident: '손의 상처가 심해졌다' },
  glass: { ttl: 16, say: ['헐 깨졌다', '내가 주울게'], see: '깨진 유리를 맨손으로 줍고 있다.',
    right: '물러서게 하고 빗자루로 쓴다',
    wrong: [['큰 조각부터 손으로 줍는다', '큰 조각이 더 깊게 벤다'], ['발로 책상 밑에 민다', '다음 사람이 밟는다'], ['일반 쓰레기통에 버린다', '치우는 분이 다친다. 따로 모아야 한다']],
    rule: '깨진 유리는 맨손으로 만지지 않고 빗자루와 쓰레받기로 치운다.', why: '작은 조각에도 깊이 베인다. 모은 유리는 따로 버린다.', accident: '유리에 손을 베였다' }
};
const REPLY = ['넵', '아 맞다', '죄송합니다', '앗 네', '알았어요'];
const KINDS = Object.keys(HAZARDS), ROUND = 90, LIVES = 5;

/* ───────── 화면과 빛 ───────── */
const renderer = new THREE.WebGLRenderer({ canvas: $('view'), antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const scene = new THREE.Scene();
scene.background = new THREE.Color('#7d8b86');
const camera = new THREE.PerspectiveCamera(32, 1, 1, 120);
scene.add(new THREE.HemisphereLight('#f4f3ee', '#8b8778', 1.75));
const sun = new THREE.DirectionalLight('#ffe2ae', 2.6);
sun.position.set(-9, 15, 9);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -13, right: 13, top: 12, bottom: -12, near: 1, far: 45 });
sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.03;
scene.add(sun);

/* ───────── 로우폴리 모형 도구 ───────── */
const mats = {};
const mat = (c, o) => { const k = c + JSON.stringify(o || ''); return mats[k] ||= new THREE.MeshLambertMaterial({ color: c, flatShading: true, ...o }); };
const glassy = (c, a = .55) => mat(c, { transparent: true, opacity: a });
const glow = c => mat(c, { emissive: c, emissiveIntensity: .7 });
function add(parent, geo, m, x = 0, y = 0, z = 0) {
  const o = new THREE.Mesh(geo, typeof m === 'string' ? mat(m) : m);
  o.position.set(x, y, z); o.castShadow = !o.material.transparent; o.receiveShadow = true;
  parent.add(o); return o;
}
const box = (w, h, d) => new THREE.BoxGeometry(w, h, d);
const cyl = (a, b, h, n = 7) => new THREE.CylinderGeometry(a, b, h, n);
const ico = (r, d = 0) => new THREE.IcosahedronGeometry(r, d);
const group = (p, x = 0, y = 0, z = 0) => { const g = new THREE.Group(); g.position.set(x, y, z); p.add(g); return g; };

/* ───────── 교실 ───────── */
const room = group(scene);
add(room, box(17, .6, 13), '#8d8471', 0, -.32, 0);
for (let i = 0; i < 16; i++) for (let j = 0; j < 12; j++) add(room, box(.985, .06, .985), pick(['#cdc6b3', '#c9c2af', '#d0cab8', '#c4bca8']), -7.5 + i, 0, -5.5 + j).castShadow = false;
add(room, box(17, 4.6, .4), '#e9e4d6', 0, 2.1, -6.3);
add(room, box(17, 1.5, .5), '#9fb7a3', 0, .7, -6.25);
// 왼쪽 벽: 창문 자리를 실제로 비워 햇빛이 바닥에 떨어진다
for (const [y, h, z, d] of [[.65, 2.1, 0, 13], [4.05, .7, 0, 13], [2.7, 2, -5.35, 2.3], [2.7, 2, -.9, 1.8], [2.7, 2, 4.45, 4.1]]) add(room, box(.4, h, d), '#e4dfd0', -8.3, y, z);
add(room, box(.5, 1.5, 13), '#9fb7a3', -8.25, .7, 0);
add(room, box(.4, .5, 13), '#9fb7a3', 8.3, .1, 0);
for (const z of [-3, 1.2]) {
  add(room, box(.06, 1.9, 2.4), glassy('#dcebee', .35), -8.3, 2.7, z);
  for (const [w, h, d, y, k] of [[.18, .12, 2.5, 3.6, 0], [.18, .12, 2.5, 1.76, 0], [.18, 1.9, .1, 2.7, 0], [.18, 1.9, .1, 2.7, -1.2], [.18, 1.9, .1, 2.7, 1.2]]) add(room, box(w, h, d), '#a9aea9', -8.12, y, z + k);
}
// 칠판과 벽보
const BOARD = new THREE.Vector3(-3.4, 3, -6);
add(room, box(6.7, 2.4, .14), '#a27a4c', BOARD.x, BOARD.y, -6.05);
add(room, box(6.4, .08, .3), '#a27a4c', BOARD.x, 1.8, -5.95);
for (const [x, c] of [[-5.4, '#fff'], [-5.1, '#ffe98a'], [-2, '#ffb3a8']]) add(room, box(.2, .05, .05), c, x, 1.87, -5.86);
add(room, box(.42, .12, .16), '#4a4f63', -1.1, 1.9, -5.88);
function sign(w, h, x, y, px, draw) {
  const c = document.createElement('canvas'); c.width = px; c.height = Math.round(px * h / w); const g = c.getContext('2d'), tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 8;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: tx })); m.position.set(x, y, -5.96); room.add(m);
  return () => { draw(g, c.width, c.height); tx.needsUpdate = true; };
}
const PEN = '"Nanum Pen Script", "Gaegu", cursive', PRINT = '"Gowun Batang", Batang, serif'; let onTitle = true;
const smears = Array.from({ length: 26 }, () => [rand(0, 1), rand(0, 1), rand(100, 420), rand(-.5, .3)]);
const board = sign(6.4, 2.1, BOARD.x, BOARD.y, 2048, (g, w, h) => {
  g.fillStyle = '#2d4a3d'; g.fillRect(0, 0, w, h); g.lineCap = 'round';
  for (const [x, y, l, a] of smears) { g.save(); g.translate(x * w, y * h); g.rotate(a); g.fillStyle = '#ffffff09'; g.fillRect(-l / 2, -30, l, 60); g.restore(); }
  const txt = (s, x, y, size, c = '#f2f3ec', a = 0) => { g.save(); g.translate(x, y); g.rotate(a); g.font = size + 'px ' + PEN; g.fillStyle = c; g.fillText(s, 0, 0); g.restore(); };
  const line = (c, lw, ...p) => { g.strokeStyle = c; g.lineWidth = lw; g.beginPath(); p.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.stroke(); };
  if (onTitle) {
    txt('오늘도 무사히,', 130, 270, 268, '#f2f3ec', -.025); txt('과학실', 420, 520, 310, '#ffe98a', -.015);
    line('#ffb3a8', 9, [425, 560], [690, 548], [1010, 556]);
  } else {
    txt('오늘 실험: 산과 염기', 110, 170, 150, '#f2f3ec', -.01); line('#f2f3ec', 6, [110, 200], [1080, 190]);
    txt('1. 보안경 쓰기!!', 130, 330, 118, '#ffe98a'); txt('2. 장난치지 말 것', 130, 450, 118); txt('3. 끝나면 정리', 130, 570, 118);
  }
  // 분필로 그린 플라스크
  line('#f2f3ec', 8, [1330, 170], [1332, 300], [1215, 528], [1240, 560], [1508, 556], [1532, 524], [1418, 298], [1420, 172]); line('#f2f3ec', 8, [1305, 168], [1448, 166]); line('#ffb3a8', 7, [1268, 432], [1320, 420], [1370, 440], [1430, 424], [1478, 430]);
  for (const [x, y, q] of [[1350, 490, 15], [1410, 470, 10], [1380, 110, 13], [1355, 60, 18]]) { g.beginPath(); g.arc(x, y, q, 0, 6.1); g.stroke(); }
  txt('떠든 사람', 1700, 330, 76); txt('민준', 1720, 420, 92, '#ffb3a8', -.06); txt('도윤', 1730, 510, 92, '#ffb3a8', .03); line('#f2f3ec', 5, [1700, 350], [1930, 344]); txt('주번 하은', 1700, 120, 76);
});
const poster = sign(2.7, 1.5, 5.7, 3, 900, (g, w, h) => {
  g.fillStyle = '#f4f2e8'; g.fillRect(0, 0, w, h); g.fillStyle = '#333'; g.textAlign = 'center'; g.font = '700 46px ' + PRINT; g.fillText('원소 주기율표', w / 2, 62); g.textAlign = 'left';
  const fam = c => c < 2 ? '#e3b4a6' : c < 12 ? '#e6d59a' : c < 17 ? '#a9c4a6' : '#a7bcd6';
  for (let y = 0; y < 7; y++) for (let c = 0; c < 18; c++) { if (y === 0 && c > 0 && c < 17 || (y === 1 || y === 2) && c > 1 && c < 12) continue; g.fillStyle = fam(c); g.fillRect(40 + c * 45.6, 88 + y * 55, 42, 51); }
  g.fillStyle = '#333'; g.font = '700 25px ' + PRINT; [['H', 0, 0], ['He', 17, 0], ['Li', 0, 1], ['Be', 1, 1], ['B', 12, 1], ['C', 13, 1], ['N', 14, 1], ['O', 15, 1], ['F', 16, 1], ['Ne', 17, 1], ['Na', 0, 2], ['Mg', 1, 2]].forEach(([t, c, y]) => g.fillText(t, 45 + c * 45.6, 121 + y * 55));
});
const motto = sign(1.5, .95, 1.6, 3.35, 500, (g, w, h) => { g.fillStyle = '#6e4f31'; g.fillRect(0, 0, w, h); g.fillStyle = '#f4f2e8'; g.fillRect(18, 18, w - 36, h - 36); g.fillStyle = '#222'; g.textAlign = 'center'; g.font = '700 30px ' + PRINT; g.fillText('급 훈', w / 2, 82); g.font = '700 52px ' + PRINT; g.fillText('다치지 말자', w / 2, 200); });
const paint = () => { board(); poster(); motto(); }; paint();
document.fonts && Promise.all([document.fonts.load('90px "Nanum Pen Script"', '오늘도무사히'), document.fonts.load('700 40px "Gowun Batang"', '원소주기율표')]).then(paint, () => {});
// 뒤쪽 수납장
for (let i = 0; i < 6; i++) { const x = -6.9 + i * 1.75; add(room, box(1.72, .95, 1), '#c6bda7', x, .5, -5.55);
  for (const k of [-1, 1]) { add(room, box(.78, .72, .05), i === 4 && k > 0 ? '#b7ab91' : '#d8d0bc', x + k * .41, .5, -5.03); add(room, box(.05, .18, .05), '#6d6a62', x + k * .1, .6, -4.98); } }
add(room, box(10.6, .1, 1.1), '#36383a', -2.5, 1.02, -5.53);
// 갈색 시약병, 책 더미, 비커
[[-7.3, 1], [-6.95, .8], [-6.55, 1.15], [-6.2, .75], [-3.2, .9]].forEach(([x, k]) => { add(room, cyl(.14, .15, .34 * k, 7), '#7b4a24', x, 1.07 + .17 * k, -5.6); add(room, cyl(.06, .07, .13, 6), '#2b2b2b', x, 1.12 + .34 * k, -5.6); add(room, box(.16, .13, .02), '#efeadb', x, 1.07 + .16 * k, -5.46); });
[['#5d7391', 0], ['#a65d4b', .09], ['#d6cfb8', .18]].forEach(([c, y], i) => { add(room, box(.7, .09, .5), c, -4.6, 1.12 + y, -5.5).rotation.y = [.1, -.2, .35][i]; });
add(room, cyl(.17, .15, .36, 8), glassy('#e4eeee', .5), -.4, 1.25, -5.5); add(room, cyl(.17, .15, .3, 8), glassy('#e4eeee', .5), 0, 1.22, -5.65);
// 청소함과 바닥의 종이 뭉치
{ const g = group(room, 3.95, 0, -5.75); add(g, cyl(.02, .02, 1.5, 5), '#b08c5a', -.12, .9).rotation.z = .1; add(g, box(.34, .25, .1), '#c7a64f', -.05, .14); }
for (const [x, z] of [[2.6, 1], [-2.2, 4.9], [6.9, 1.1]]) add(room, ico(.1), '#f4f2ea', x, .12, z);
{ const m = group(room, 1.4, 1.08, -5.55); // 현미경
  add(m, box(.5, .1, .5), '#173b40', 0, .05); add(m, box(.12, .6, .14), '#173b40', 0, .35, -.18); const t = add(m, cyl(.09, .09, .55, 6), '#f4f0e4', 0, .55, .02); t.rotation.x = .35; add(m, box(.34, .05, .3), '#54747a', 0, .28, .02); }
// 화분
for (const [x, z] of [[-7.4, 5.2]]) { const g = group(room, x, 0, z);
  add(g, cyl(.38, .28, .55, 6), '#8a5a43', 0, .3); for (let i = 0; i < 6; i++) { const l = add(g, new THREE.ConeGeometry(.2, .95, 4), i % 2 ? '#5b7d4c' : '#74935c', Math.cos(i) * .16, .95, Math.sin(i) * .16); l.rotation.set(Math.sin(i * 1.05) * .5, 0, -Math.cos(i * 1.05) * .5); } }
// 소화기
{ const g = group(room, 3.05, 0, -5.8); add(g, cyl(.2, .2, .75, 8), '#e23f2a', 0, .5); add(g, cyl(.08, .2, .14, 8), '#e23f2a', 0, .94); add(g, box(.3, .08, .1), '#173b40', .05, 1.05); }
// 세척대
const SINK = new THREE.Vector3(5.7, 0, -5.3), sink = group(room, SINK.x, 0, -5.5), water = [];
add(sink, box(3.4, .95, 1.1), '#b9bfbb', 0, .5); add(sink, box(3.6, .14, 1.2), '#dfe3e0', 0, 1.02);
for (const x of [-.8, .8]) { add(sink, box(1.1, .04, .7), '#8f9896', x, 1.1, .05); add(sink, cyl(.06, .06, .55, 6), '#a9bcc0', x, 1.35, -.35); add(sink, box(.1, .1, .45), '#a9bcc0', x, 1.62, -.16);
  const w = add(sink, cyl(.05, .08, .5, 5), glassy('#8fe0ff', .85), x, 1.35, .04); w.visible = false; water.push(w); }

/* ───────── 사람 ───────── */
function person({ coat, hair, skin = '#f3c19a', pants = '#3b5670', style = 0, vest, tall = 1, wide = 1 }) {
  const g = new THREE.Group(); g.scale.set(wide, tall, wide); const p = { g, walk: 0 };
  p.legs = [-1, 1].map(s => { const l = group(g, s * .15, .55); add(l, box(.2, .5, .24), pants, 0, -.24); add(l, box(.22, .12, .36), '#263f44', 0, -.48, .05); return l; });
  p.top = group(g, 0, .5);
  add(p.top, cyl(.26, .4, .78, 7), coat, 0, .36);
  if (vest) { add(p.top, cyl(.29, .39, .5, 7), vest, 0, .47); add(p.top, cyl(.36, .375, .09, 7), '#b9bcb8', 0, .38); }
  else add(p.top, box(.16, .3, .06), pants, 0, .57, .27);
  p.arms = [-1, 1].map(s => { const a = group(p.top, s * .31, .68); add(a, box(.17, .46, .19), coat, s * .03, -.2); const h = add(a, ico(.115), skin, s * .03, -.48); a.hand = h; return a; });
  p.head = group(p.top, 0, 1.08);
  add(p.head, ico(.37, 1), skin);
  const h = add(p.head, ico(.41, 1), hair, 0, .09, -.07); h.scale.set(1.02, .92, .95);
  const fringe = add(p.head, box(.56, .14, .16), hair, 0, .25, .24); fringe.rotation.x = -.35;
  if (style === 1) for (const s of [-1, 1]) add(p.head, ico(.17), hair, s * .42, .02, -.08);
  if (style === 2) { const t = add(p.head, new THREE.ConeGeometry(.15, .55, 5), hair, 0, -.02, -.47); t.rotation.x = 2.7; }
  if (style === 3) add(p.head, ico(.19), hair, 0, .5, -.08);
  for (const s of [-1, 1]) add(p.head, box(.06, .1, .04), '#1d2f33', s * .13, -.01, .355);
  p.mouth = add(p.head, box(.1, .03, .03), '#8d4a3e', 0, -.16, .335);
  p.goggles = group(p.head, 0, 0, .03);
  for (const s of [-1, 1]) { add(p.goggles, box(.27, .2, .07), '#59686b', s * .145, 0, .36); add(p.goggles, box(.2, .13, .09), '#dfeaea', s * .145, 0, .365); add(p.goggles, box(.04, .1, .42), '#59686b', s * .36, 0, .14); add(p.goggles, box(.05, .08, .03), '#1d2f33', s * .135, -.005, .415); }
  scene.add(g); return p;
}
function stride(p, dt, moving) {
  p.walk = moving ? p.walk + dt * 11 : 0;
  const s = Math.sin(p.walk) * .7; p.legs[0].rotation.x = s; p.legs[1].rotation.x = -s; p.g.position.y = moving ? Math.abs(Math.sin(p.walk)) * .06 : 0;
  return s;
}

/* ───────── 실험대 6개 ───────── */
const LOOKS = [ // 이름, 키, 옷이 모두 다른 한 반
  { name: '서윤', hair: '#2a2321', pants: '#39424f', style: 2, tall: .95, wide: .95 }, { name: '민준', hair: '#191b1d', pants: '#7a2f38', style: 0, tall: 1.12, coat: '#efece0' },
  { name: '하은', hair: '#5a3b28', pants: '#39424f', style: 1, tall: .9, skin: '#f0c8a6' }, { name: '지호', hair: '#26201e', pants: '#7a2f38', style: 0, tall: .98, wide: 1.13, skin: '#e2ab82' },
  { name: '예린', hair: '#1d1d20', pants: '#7a2f38', style: 3, tall: 1.03, skin: '#f0c8a6', coat: '#f1efe8' }, { name: '도윤', hair: '#3a2a20', pants: '#39424f', style: 0, tall: .88, wide: .98, coat: '#ebe7d8' }];
const stations = LOOKS.map((look, i) => {
  const x = [-5, 0, 5][i % 3], z = i < 3 ? -1.2 : 3.2, d = group(scene, x, 0, z);
  add(d, box(3, .12, 1.15), '#2c2e30', 0, .93); add(d, box(2.7, .16, .95), '#b98f5c', 0, .8);
  for (const a of [-1, 1]) add(d, box(.16, .8, .95), '#a87f4e', a * 1.25, .4);
  add(d, box(2.3, .3, .06), '#c59b67', 0, .6, .4);
  // 책상마다 다르게 어질러진 물건
  const f = i % 2 ? -1 : 1, jx = [.05, -.12, .1, 0, -.08, .14][i];
  const nb = group(d, f * -.55, 1, .34); nb.rotation.y = [.3, -.2, .1, -.45, .2, -.1][i]; add(nb, box(.46, .03, .32), ['#d9d4c4', '#6d8299', '#b9685a', '#d9d4c4', '#c9b25e', '#6b8a70'][i], 0, .02); add(nb, box(.4, .02, .27), '#fbfaf5', .02, .04); add(nb, cyl(.014, .014, .34, 5), '#3a4d7d', .05, .07).rotation.set(Math.PI / 2, 0, .7);
  if (i % 3 !== 1) add(d, box(.42, .1, .13), ['#7f5c78', '', '#4d6b7a', '#3f4a42', '', '#8a4b3c'][i], f * 1.05, 1.05, .4).rotation.y = .3 * f;
  const stool = group(d, f * -1.02, 0, -1.02); add(stool, cyl(.27, .27, .08, 8), '#b98f5c', 0, .58); for (const [a, b] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) add(stool, box(.05, .55, .05), '#54585a', a * .16, .28, b * .16);
  if (i !== 2) { const bag = group(d, f * 1.2, 0, -.95); bag.rotation.y = i; add(bag, box(.48, .56, .28), ['#3d4a5e', '#2f2f33', '', '#6b3b3f', '#56614f', '#8f8a7c'][i], 0, .3); add(bag, box(.36, .26, .1), ['#4c5b72', '#424247', '', '#7f484c', '#66735d', '#a29d8d'][i], 0, .22, .18); }
  // 알코올램프
  const lamp = group(d, -.1, 1, .12);
  add(lamp, cyl(.12, .2, .2, 7), glassy('#c3cfd6', .75), 0, .1); add(lamp, cyl(.06, .08, .1, 6), '#f4f0e4', 0, .24);
  const flame = group(lamp, 0, .28); add(flame, new THREE.ConeGeometry(.1, .32, 5), glow('#ff8b2b'), 0, .15).castShadow = false; add(flame, new THREE.ConeGeometry(.05, .18, 5), glow('#ffe27a'), 0, .1, .05).castShadow = false;
  const cap = add(lamp, cyl(.1, .13, .2, 7), '#f4f0e4', .42, .1, .1);
  // 플라스크
  const col = ['#c4505c', '#3f7fa8', '#d3a63c', '#4d8f86', '#c97b94', '#5f6fa8'][i], fl = group(d, f * (.76 + jx), 1, jx - .1);
  add(fl, new THREE.ConeGeometry(.29, .5, 7, 1), glassy('#e6fbff', .4), 0, .27); add(fl, cyl(.17, .27, .2, 7), col, 0, .12); add(fl, cyl(.07, .08, .24, 6), glassy('#e6fbff', .6), 0, .52);
  // 시험관대
  const rack = group(d, f * -1.05, 1, -.2 - jx); add(rack, box(.62, .07, .22), '#c98b4b', 0, .22); add(rack, box(.62, .06, .26), '#c98b4b', 0, .03);
  for (const s of [-1, 1]) add(rack, box(.05, .26, .22), '#a5683a', s * .3, .13);
  for (let k = 0; k < 3; k++) { add(rack, cyl(.05, .05, .36, 6), glassy('#e6fbff', .5), -.18 + k * .18, .26); add(rack, cyl(.045, .04, .15, 6), ['#ef6a48', '#ffc53d', '#3fa7d6'][(k + i) % 3], -.18 + k * .18, .16); }
  // 손에 드는 시험관
  const s = person({ coat: '#f7f6f0', ...look });
  const tube = group(s.arms[1], .03, -.52, 0); add(tube, cyl(.065, .055, .5, 6), glassy('#e6fbff', .6), 0, -.18); add(tube, cyl(.05, .05, .24, 6), '#ff5b3b', 0, -.1); tube.visible = false;
  const stain = add(s.arms[1], ico(.16), glow('#9be03f'), .03, -.48, .02); stain.visible = false;
  // 깨진 유리
  const shards = group(scene, x + 2.05, .05, z + .45); for (let k = 0; k < 9; k++) { const t = add(shards, new THREE.TetrahedronGeometry(rand(.09, .2)), mat('#c9f3ff', { emissive: '#5fb4c8', emissiveIntensity: .3 }), rand(-.45, .45), .04, rand(-.3, .3)); t.scale.y = .35; t.rotation.y = rand(0, 6); } shards.visible = false;
  const home = new THREE.Vector3(x, 0, z - 1); s.g.position.copy(home);
  const el = document.createElement('button'); el.className = 'mark'; el.innerHTML = '<span></span><i></i>'; el.hidden = true; $('marks').append(el);
  const st = { i, name: look.name, say: 0, x, z, d, s, lamp, flame, cap, fl, tube, stain, shards, home, el, mode: 'home', hz: null, cool: 0, fire: 0, seed: rand(0, 9), path: [] };
  el.onclick = () => goStation(st);
  return st;
});
const sinkTag = document.createElement('div'); sinkTag.className = 'mark sink'; sinkTag.textContent = '세척대 여기'; sinkTag.hidden = true; $('marks').append(sinkTag);

const player = person({ coat: '#f7f6f0', vest: '#cfd64a', hair: '#1d1b1c', pants: '#2e3338', tall: 1.14, wide: 1.06 });
const broom = group(player.arms[1], .03, -.45); add(broom, cyl(.03, .03, 1, 5), '#a5683a', 0, .05); add(broom, box(.36, .22, .12), '#c7a64f', 0, -.5); broom.visible = false;

/* ───────── 파편과 연기 ───────── */
const bits = [];
const BG = [new THREE.TetrahedronGeometry(1), ico(1)];
for (let i = 0; i < 150; i++) { const m = new THREE.Mesh(BG[i % 2], new THREE.MeshLambertMaterial({ flatShading: true })); m.visible = false; scene.add(m); bits.push({ m, life: 0 }); }
let bi = 0;
function puff(pos, colors, n, { up = 2, spread = 1.5, size = .12, life = .9, grav = 5, grow = 0 } = {}) {
  for (let i = 0; i < n; i++) { const b = bits[bi = (bi + 1) % bits.length]; const c = pick(colors);
    b.m.position.set(pos.x + rand(-.15, .15), pos.y + rand(-.1, .1), pos.z + rand(-.15, .15)); b.m.material.color.set(c); b.m.material.emissive.set(c).multiplyScalar(.35);
    b.v = new THREE.Vector3(rand(-1, 1) * spread, rand(.4, 1) * up, rand(-1, 1) * spread); b.size = size * rand(.6, 1.3); b.life = b.max = life * rand(.7, 1.2); b.g = grav; b.grow = grow; b.m.visible = true; }
}
function stepBits(dt) { for (const b of bits) if (b.life > 0) { b.life -= dt; b.v.y -= b.g * dt; b.m.position.addScaledVector(b.v, dt); if (b.m.position.y < .06) { b.m.position.y = .06; b.v.set(0, 0, 0); }
  b.m.rotation.x += dt * 4; b.m.rotation.y += dt * 3; const k = b.life / b.max; b.m.scale.setScalar(Math.max(.001, b.size * (1 + b.grow * (1 - k)) * Math.min(1, k * 2.5))); if (b.life <= 0) b.m.visible = false; } }

/* ───────── 소리 ───────── */
let ac, muted = false;
function beep(notes, type = 'triangle', vol = .12) {
  if (muted) return;
  try { ac ||= new (window.AudioContext || window.webkitAudioContext)(); if (ac.state === 'suspended') ac.resume();
    notes.forEach(([f, at, len]) => { const o = ac.createOscillator(), g = ac.createGain(), t = ac.currentTime + at; o.type = type; o.frequency.value = f; g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(.001, t + len); o.connect(g).connect(ac.destination); o.start(t); o.stop(t + len); });
  } catch { /* 소리 없이 진행 */ }
}
const SFX = { alert: () => beep([[620, 0, .12], [820, .11, .16]]), good: () => beep([[523, 0, .12], [659, .09, .12], [784, .18, .25]]), wrong: () => beep([[210, 0, .22]], 'square', .06), boom: () => beep([[130, 0, .4], [82, .08, .6]], 'sawtooth', .14), tick: () => beep([[980, 0, .05]], 'sine', .07), bell: () => beep([659, 523, 587, 392, 392, 587, 659, 523].map((f, i) => [f, i * .42 + (i > 3 ? .25 : 0), .7]), 'sine', .11) };

/* ───────── 이동과 길찾기 ───────── */
const R = .36, inRoom = (x, z) => x > -7.7 && x < 7.7 && z > -4.6 && z < 5.6;
const solid = (x, z) => !inRoom(x, z) || stations.some(s => Math.abs(x - s.x) < 1.5 + R && z > s.z - 1.4 - R * .6 && z < s.z + .57 + R);
const stDist = (s, p) => { const dx = Math.max(0, Math.abs(p.x - s.x) - 1.5), dz = Math.max(0, s.z - 1.4 - p.z, p.z - s.z - .57); return Math.hypot(dx, dz); };
const C = .5, W = 31, H = 21, cx = i => -7.5 + (i % W) * C, cz = i => -4.5 + Math.floor(i / W) * C;
const free = Array.from({ length: W * H }, (_, i) => !solid(cx(i), cz(i)));
function nearCell(x, z) { let b = -1, bd = 1e9; free.forEach((f, i) => { if (f) { const d = Math.hypot(cx(i) - x, cz(i) - z); if (d < bd) { bd = d; b = i; } } }); return b; }
function findPath(from, ok) {
  const a = nearCell(from.x, from.z), prev = new Map([[a, -1]]), q = [a];
  for (let h = 0; h < q.length; h++) { const c = q[h];
    if (ok(cx(c), cz(c), c)) { const out = []; for (let k = c; k !== -1; k = prev.get(k)) out.unshift({ x: cx(k), z: cz(k) }); return out; }
    const i = c % W, j = Math.floor(c / W);
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) { const x = i + dx, z = j + dz, n = z * W + x;
      if (x < 0 || z < 0 || x >= W || z >= H || prev.has(n) || !free[n] || (dx && dz && !(free[j * W + x] && free[z * W + i]))) continue; prev.set(n, c); q.push(n); } }
  return [];
}
const clear = (a, b) => { const n = Math.ceil(Math.hypot(b.x - a.x, b.z - a.z) / .15); for (let i = 1; i <= n; i++) if (solid(a.x + (b.x - a.x) * i / n, a.z + (b.z - a.z) * i / n)) return false; return true; };
let path = []; const keys = new Set();
const turn = (g, dx, dz, dt) => { let d = Math.atan2(dx, dz) - g.rotation.y; d = Math.atan2(Math.sin(d), Math.cos(d)); g.rotation.y += d * Math.min(1, dt * 14); };
function follow(g, pts, speed, dt, smooth) { // 길을 따라 한 걸음
  if (!pts.length) return false;
  if (smooth) while (pts.length > 1 && clear(g.position, pts[1])) pts.shift();
  const dx = pts[0].x - g.position.x, dz = pts[0].z - g.position.z, d = Math.hypot(dx, dz), step = speed * dt;
  if (d <= step) { g.position.x = pts[0].x; g.position.z = pts[0].z; pts.shift(); } else { g.position.x += dx / d * step; g.position.z += dz / d * step; }
  if (d > .01) turn(g, dx, dz, dt); return true;
}
function goStation(st) { if (G.on && !G.busy) path = st.mode === 'follow' ? goSink() : findPath(player.g.position, (x, z) => stDist(st, { x, z }) < .7 && !(st.hz?.kind === 'glass' && x < st.x)); }
const goSink = () => findPath(player.g.position, (x, z) => Math.hypot(x - SINK.x, z + 4.5) < .6);

/* ───────── 게임 진행 ───────── */
const store = { get() { try { return +localStorage.getItem('lab-safety-best') || 0; } catch { return 0; } }, set(v) { try { localStorage.setItem('lab-safety-best', v); } catch { /* 저장 불가 */ } } };
const G = { on: false, period: 1, time: ROUND, lives: LIVES, score: 0, combo: 0, spawn: 0, busy: null, near: null, log: {}, shake: 0, last: null, trail: [] };
const SCREENS = ['title', 'rules', 'paused', 'report'];
function show(id) { SCREENS.forEach(s => $(s).hidden = s !== id); const w = id === 'title' || (id === 'rules'); if (w !== onTitle) { onTitle = w; board(); } }
// 사고 다섯 번이면 正 자가 완성된다
const tally = n => '<svg viewBox="0 0 24 24">' + ['M4 4 20 3.500', 'M12 4 12.300 20', 'M12 11.500 18 11', 'M7 11 6.800 20', 'M2.500 20.500 21.500 20'].map((d, i) => `<path class="${i < n ? 'on' : ''}" d="${d}"/>`).join('') + '</svg>';
let toastT;
function toast(msg, kind = '', ms = 2400) { const t = $('toast'); t.textContent = msg; t.className = 'on ' + kind; clearTimeout(toastT); toastT = setTimeout(() => t.className = '', ms); }
function hud() {
  $('tally').innerHTML = tally(LIVES - G.lives); $('tally').ariaLabel = `${LIVES - G.lives}번, 다섯 번이면 중단`;
  $('score').textContent = G.score.toLocaleString('ko-KR'); $('combo').textContent = G.combo > 1 ? `${G.combo}번 연속` : '';
  $('periodName').textContent = `${G.period}교시`;
}
function resetStation(s) { s.mode = 'home'; s.hz = null; s.cool = 0; s.fire = 0; s.path = []; s.say = 0; s.s.g.position.copy(s.home); s.s.g.rotation.y = 0; s.el.hidden = true; }
function start(period) {
  Object.assign(G, { on: true, period, time: ROUND, lives: LIVES, score: 0, combo: 0, spawn: 1.2, busy: null, near: null, last: null, trail: [], notes: [], log: Object.fromEntries(KINDS.map(k => [k, { ok: 0, bad: 0, acc: 0 }])) });
  stations.forEach(resetStation); path = []; keys.clear(); player.g.position.set(-2.5, 0, .8); $('ask').hidden = true; sinkTag.hidden = true; broom.visible = false;
  show(null); $('hud').hidden = false; $('time').className = ''; hud(); toast('이상한 짓 하는 애한테 가 보자'); SFX.bell();
}
function spawn() {
  const active = stations.filter(s => s.hz), t = 1 - G.time / ROUND, max = 2 + (t > .3) + (t > .65) + (G.period > 2);
  if (active.length >= max) return;
  const open = stations.filter(s => !s.hz && s.mode === 'home' && s.cool <= 0); if (!open.length) return;
  const kinds = KINDS.filter(k => k !== G.last && !(k === 'chem' && active.some(s => s.hz.kind === 'chem')));
  // 아직 안 나온 위험을 먼저 보여 준다
  const seen = k => G.log[k].seen, fresh = kinds.filter(k => !seen(k)), kind = pick(fresh.length ? fresh : kinds), h = HAZARDS[kind], st = pick(open);
  const ttl = h.ttl * Math.max(.65, 1 - .1 * (G.period - 1)); G.last = kind; G.log[kind].seen = true;
  st.hz = { kind, line: pick(h.say), ttl, left: ttl, opts: shuffle([{ t: h.right, ok: true }, ...shuffle([...h.wrong]).slice(0, 2).map(([t, no]) => ({ t, no }))]) };
  st.el.ariaLabel = `${st.name}: ${h.see}`; st.el.firstChild.textContent = st.hz.line; SFX.alert();
  if (kind === 'glass') puff({ x: st.x + 2.05, y: .3, z: st.z + .45 }, ['#c9f3ff', '#ffffff'], 8);
  if (kind === 'chem') puff({ x: st.x + .3, y: 1.3, z: st.z - .6 }, ['#9be03f'], 9);
}
const note = (st, k, acc, text) => G.notes.push({ at: Math.round(ROUND - G.time), who: st.name, k, acc, text });
function choose(n) {
  const st = G.near, o = st?.hz?.opts[n]; if (!G.on || !o || o.off || G.busy) return;
  const k = st.hz.kind;
  if (!o.ok) { o.off = true; G.combo = 0; G.log[k].bad++; st.hz.left -= st.hz.ttl * .25; note(st, k, 0, `조치 실수: ${o.t}`); toast(o.no, 'bad', 3200); SFX.wrong(); drawAsk(st); hud(); return; }
  path = [];
  if (k === 'chem') { st.mode = 'follow'; st.hz.left = st.hz.ttl = 15; G.trail = [player.g.position.clone()]; toast('따라온다. 세척대로!'); beep([[523, 0, .12], [659, .1, .2]]); return; }
  $('opt' + n).className = 'yes'; G.busy = { st, t: 0, len: k === 'glass' ? 1.1 : .7 }; broom.visible = k === 'glass';
}
function solve(st) {
  const h = st.hz, bonus = Math.round(100 * clamp(h.left / h.ttl, 0, 1)); G.combo++;
  G.score += Math.round((100 + bonus) * (1 + Math.min(G.combo - 1, 10) * .1)); G.log[h.kind].ok++;
  st.hz = null; st.cool = 4; st.say = 1.4; st.el.firstChild.textContent = pick(REPLY); SFX.good(); hud();
}
function accident(st) {
  const k = st.hz.kind, h = HAZARDS[k]; G.log[k].acc++; G.lives--; note(st, k, 1, h.accident); G.combo = 0; st.hz = null; st.cool = 7; G.shake = calm ? 0 : .5;
  if (G.busy?.st === st) { G.busy = null; broom.visible = false; }
  if (st.mode === 'follow') { st.mode = 'return'; st.path = findPath(st.s.g.position, (x, z) => stDist(st, { x, z }) < .7); }
  st.fire = k === 'lamp' ? 5 : 0; const at = { x: st.x, y: 1.4, z: st.z };
  puff(at, k === 'lamp' ? ['#ff8b2b', '#ffd05a', '#e23f2a'] : k === 'glass' ? ['#c9f3ff'] : ['#9be03f', '#ff5b3b'], 16, { up: 5, spread: 2.6, size: .16 });
  puff(at, ['#56696c', '#7d8f90', '#a7b4b2'], 12, { up: 1.6, spread: .7, size: .24, life: 2.2, grav: -.3, grow: 1.5 });
  toast(`${st.name}: ${h.accident}`, 'bad', 3000); SFX.boom(); $('flash').className = 'on'; setTimeout(() => $('flash').className = '', 90); hud();
  if (G.lives <= 0) finish(false);
}
function finish(win) {
  G.on = false; $('hud').hidden = true; $('ask').hidden = true; sinkTag.hidden = true; stations.forEach(s => s.el.hidden = true); G.near = null; G.busy = null; broom.visible = false;
  const acc = LIVES - G.lives, best = store.get(); if (G.score > best) store.set(G.score);
  if (win) SFX.bell(); $('toast').className = '';
  $('rPeriod').textContent = G.period; $('rScore').textContent = G.score.toLocaleString('ko-KR'); $('rAcc').innerHTML = acc ? `${acc}번` : '없음';
  $('stamp').textContent = !win ? '다시\n하세요' : !G.notes.length ? '참\n잘했어요' : acc < 3 ? '잘했어요' : '노력\n하세요';
  $('repNote').textContent = (win ? acc ? '선생님이 돌아오셨다. 들킨 것 같다.' : G.notes.length ? '선생님이 돌아오셨다. 큰일은 없었다.' : '선생님이 돌아오셨다. 아무 일도 없었다.' : '사고가 다섯 번 나서 실험을 멈췄다.') + (G.score > best ? ' 최고 기록이다.' : best ? ` 최고 기록은 ${best.toLocaleString('ko-KR')}점.` : '');
  $('noteRows').innerHTML = G.notes.map(n => `<tr class="${n.acc ? 'acc' : ''}"><td class="${n.acc ? 'acc' : ''}">${n.at}초</td><td class="${n.acc ? 'acc' : ''}">${n.who}</td><td class="${n.acc ? 'acc' : ''}">${n.text}</td></tr>`).join('');
  const miss = KINDS.filter(k => G.log[k].acc + G.log[k].bad); $('notes').hidden = !G.notes.length; $('review').hidden = !miss.length;
  $('repList').innerHTML = miss.map(k => `<li><b>${HAZARDS[k].rule}</b> ${HAZARDS[k].why}</li>`).join('');
  $('next').hidden = !win; setTimeout(() => { if (!G.on) show('report'); $('report').scrollTop = 0; }, win ? 300 : 1100);
}
function drawAsk(st) {
  $('askTitle').innerHTML = `${st.name} <span>${HAZARDS[st.hz.kind].see} 어떻게 할까?</span>`;
  $('choices').innerHTML = st.hz.opts.map((o, i) => `<button id="opt${i}" ${o.off ? 'class="no" disabled' : ''}><b>${'①②③'[i]}</b>${o.t}</button>`).join('');
  st.hz.opts.forEach((_, i) => $('opt' + i).onclick = () => choose(i));
}

/* ───────── 학생 동작 ───────── */
function pose(st, t, dt) {
  const { s, hz } = st, k = st.mode === 'home' ? hz?.kind : null, w = t * 2 + st.seed, e = Math.min(1, dt * 9);
  const to = (o, x, y, z) => { o.rotation.x += (x - o.rotation.x) * e; o.rotation.y += (y - o.rotation.y) * e; o.rotation.z += (z - o.rotation.z) * e; };
  const [L, Rr] = s.arms, late = hz ? 1 - hz.left / hz.ttl : 0;
  let gx = st.home.x, gz = st.home.z, crouch = 0, ry = 0;
  st.tube.visible = k === 'tube'; st.shards.visible = k === 'glass'; st.stain.visible = hz?.kind === 'chem';
  s.goggles.position.y += ((k === 'goggles' ? .34 : 0) - s.goggles.position.y) * e; s.goggles.rotation.x = -s.goggles.position.y * 1.3;
  let lean = .08, nod = Math.sin(w * .6) * .08;
  if (st.mode !== 'home') { to(L, -.3, 0, -.1); to(Rr, -1.5, 0, 0); to(s.top, .05, 0, 0); to(s.head, 0, 0, 0); }
  else if (k === 'goggles') { to(L, -2.4, 0, .55 + Math.sin(w * 4) * .12); to(Rr, -1, 0, 0); }
  else if (k === 'tube') { const side = st.i % 3 === 2 ? -1 : 1; ry = side * .9; to(L, -.9, 0, 0); to(Rr, -1.75 + Math.sin(w * 6) * .05 * (1 + late * 2), 0, 0); if (Math.random() < dt * (3 + late * 9)) { const p = st.tube.getWorldPosition(new THREE.Vector3()); puff({ x: p.x + side * .35, y: p.y, z: p.z + .2 }, ['#ff8b6b', '#fff'], 1, { up: 1.4, spread: .5, size: .07, grav: 1 }); } }
  else if (k === 'lamp') { lean = .42; nod = .1; to(L, -.6, 0, -.2); to(Rr, -.6, 0, .2); if (Math.sin(w * 2) > .5 && Math.random() < dt * 12) puff({ x: st.x, y: 1.5, z: st.z - .3 }, ['#ffffff', '#d9f0ef'], 1, { up: .1, spread: .4, size: .08, life: .5, grav: 0 }); }
  else if (k === 'chem') { to(L, -1.5 + Math.sin(w * 9) * .3, 0, .3); to(Rr, -1.9 + Math.sin(w * 11) * .4, 0, .3); nod = Math.sin(w * 7) * .15; }
  else if (k === 'glass') { gx = st.x + 2.05; gz = st.z - .35; crouch = .24; lean = .7; to(L, -1, 0, 0); to(Rr, -1.1 + Math.sin(w * 2) * .25, 0, 0); }
  else { to(L, -1.05 + Math.sin(w) * .15, 0, .15); to(Rr, -1.15 + Math.sin(w * 1.3 + 1) * .2, 0, -.1); ry = Math.sin(w * .3) * .25; }
  if (st.mode === 'home') { const dx = gx - s.g.position.x, dz = gz - s.g.position.z; s.g.position.x += dx * e * .7; s.g.position.z += dz * e * .7; s.g.position.y = 0; to(s.top, lean, 0, 0); to(s.head, nod, Math.sin(w * .4) * .2, 0); s.g.rotation.y += (ry - s.g.rotation.y) * e; }
  s.top.position.y += (.5 - crouch - s.top.position.y) * e; for (const l of s.legs) l.scale.y = .999 - (.5 - s.top.position.y) * 1.6, l.position.y = .55 - (.5 - s.top.position.y);
  s.mouth.scale.set(k === 'lamp' ? .6 : 1, hz && k !== 'goggles' ? 3 : 1, 1);
  // 불꽃
  const lit = st.i % 2 === 0 || k === 'lamp'; st.flame.visible = lit && !st.capT; st.flame.scale.setScalar((k === 'lamp' ? 1.3 + late * 1.6 : 1) * (1 + Math.sin(t * 13 + st.seed) * .1)); st.flame.rotation.x = k === 'lamp' && Math.sin(w * 2) > .3 ? .6 : 0;
  st.capT = Math.max(0, (st.capT || 0) - dt); st.cap.position.set(st.capT ? 0 : .42, st.capT ? .32 : .1, st.capT ? 0 : .1);
  if (st.fire > 0) { st.fire -= dt; if (Math.random() < dt * 30) puff({ x: st.x + rand(-.8, .8), y: 1.1, z: st.z }, ['#ff8b2b', '#ffd05a', '#e23f2a'], 1, { up: 2, spread: .3, size: .22, life: .7, grav: -1 }); if (Math.random() < dt * 8) puff({ x: st.x, y: 1.8, z: st.z }, ['#56696c'], 1, { up: 1.5, spread: .4, size: .25, life: 1.6, grav: -.5, grow: 1.2 }); }
}
function escort(st, dt) {
  const g = st.s.g; let moving = false;
  if (st.mode === 'follow') {
    const tail = G.trail.at(-1), p = player.g.position; if (Math.hypot(tail.x - p.x, tail.z - p.z) > .3) G.trail.push(p.clone());
    if (Math.hypot(g.position.x - p.x, g.position.z - p.z) > 1) moving = follow(g, G.trail.length > 1 ? G.trail : [p], 5.6, dt); if (!G.trail.length) G.trail.push(p.clone());
    if (Math.hypot(p.x - SINK.x, p.z + 4.5) < 1.7) { st.mode = 'wash'; st.wash = 1.8; st.path = [{ x: SINK.x + .8, z: -4.55 }]; toast('흐르는 물에 충분히'); solve(st); }
  } else if (st.mode === 'wash') {
    moving = follow(g, st.path, 5, dt);
    if (!moving) { turn(g, 0, -1, dt); st.wash -= dt; water[1].visible = true; if (Math.random() < dt * 20) puff({ x: SINK.x + .8, y: 1.2, z: -5.3 }, ['#8fe0ff', '#fff'], 1, { up: 1.5, spread: .7, size: .07 }); if (st.wash <= 0) { water[1].visible = false; st.mode = 'return'; st.path = findPath(g.position, (x, z) => stDist(st, { x, z }) < .7); } }
  } else if (st.mode === 'return') { moving = follow(g, st.path, 4.5, dt, true); if (!moving) { st.mode = 'home'; st.cool = 3; } }
  if (st.mode !== 'home') stride(st.s, dt, moving); else st.s.legs.forEach(l => l.rotation.x = 0);
}

/* ───────── 카메라 ───────── */
const look = new THREE.Vector3(0, .6, -.3), v = new THREE.Vector3(); let vw = 1, vh = 1, dist = 30, narrow = false;
function resize() {
  vw = innerWidth; vh = innerHeight; renderer.setSize(vw, vh, false); camera.aspect = vw / vh; camera.updateProjectionMatrix();
  const tan = Math.tan(camera.fov * Math.PI / 360), fitW = 18.4 / (2 * tan * camera.aspect), fitH = 13.2 / (2 * tan); dist = Math.max(fitH, Math.min(fitW, 34)); narrow = fitW > 34;
}
addEventListener('resize', resize); resize();
const eye = new THREE.Vector3(), wantEye = new THREE.Vector3(), wantLook = new THREE.Vector3(); let placed = false;
function moveCamera(dt, t) {
  const p = player.g.position, tan = Math.tan(camera.fov * Math.PI / 360), half = tan * camera.aspect * dist, lim = Math.max(0, 9 - half);
  if (onTitle) { const d = Math.max(9.4, 7.1 / (2 * tan * camera.aspect)), below = $('title').hidden ? 0 : $('title').offsetHeight / vh * tan * d;
    wantLook.set(BOARD.x, BOARD.y - .35 - below * (vw < 700 ? 1.05 : .75), -6); wantEye.set(BOARD.x + 1.1, wantLook.y + d * .1 + .5, -6 + d); if (!calm) wantEye.x += Math.sin(t * .3) * .35;
  } else { wantLook.set(narrow ? clamp(p.x, -lim, lim) : 0, .6, !$('ask').hidden && vh < 700 ? .6 : .2); wantEye.set(wantLook.x, wantLook.y + dist * .74, wantLook.z + dist * .67); }
  const e = placed ? Math.min(1, dt * 4) : 1; placed = true; look.lerp(wantLook, e); eye.lerp(wantEye, e);
  G.shake = Math.max(0, G.shake - dt); const q = G.shake * .5;
  camera.position.set(eye.x + rand(-q, q), eye.y + rand(-q, q), eye.z); camera.lookAt(look);
}
function placeMark(el, x, y, z, half = 30) { v.set(x, y, z).project(camera); const bottom = $('ask').hidden ? 40 : $('ask').offsetHeight + 46; el.hidden = false; el.style.transform = `translate(${clamp((v.x + 1) / 2 * vw, half, vw - half)}px,${clamp((1 - v.y) / 2 * vh, 100, vh - bottom)}px)`; }

/* ───────── 매 프레임 ───────── */
function update(dt) {
  const p = player.g.position; let moving = false, held = 0;
  const before = Math.ceil(G.time); G.time -= dt; const sec = Math.max(0, Math.ceil(G.time));
  if (sec !== before) { if (sec <= 10 && sec > 0) SFX.tick(); $('time').className = sec <= 10 ? 'late' : ''; }
  $('time').textContent = sec; if (G.time <= 0) return finish(true);
  if (G.busy) { const b = G.busy; b.t += dt; held = 1; turn(player.g, b.st.s.g.position.x - p.x, b.st.s.g.position.z - p.z, dt);
    if (b.t >= b.len) { G.busy = null; broom.visible = false; if (b.st.hz.kind === 'lamp') b.st.capT = 2.5; solve(b.st); } }
  else {
    let dx = (keys.has('d') ? 1 : 0) - (keys.has('a') ? 1 : 0), dz = (keys.has('s') ? 1 : 0) - (keys.has('w') ? 1 : 0);
    if (dx || dz) { path = []; const n = 5.4 * dt / Math.hypot(dx, dz), ox = p.x, oz = p.z; if (!solid(p.x + dx * n, p.z)) p.x += dx * n; if (!solid(p.x, p.z + dz * n)) p.z += dz * n; moving = p.x !== ox || p.z !== oz; turn(player.g, dx, dz, dt); }
    else moving = follow(player.g, path, 5.4, dt, true);
  }
  const sw = stride(player, dt, moving); player.arms[0].rotation.x = held ? -1.2 : -sw; player.arms[1].rotation.x = held ? -1 + Math.sin(G.busy ? G.busy.t * 16 : 0) * .4 : sw;
  // 위험
  G.spawn -= dt; if (G.spawn <= 0) { spawn(); const t = 1 - G.time / ROUND; G.spawn = (5.2 - 2.4 * t) / (1 + .15 * (G.period - 1)) * rand(.85, 1.15); }
  let near = null, nd = .95;
  for (const st of stations) { st.cool -= dt; if (!st.hz || st.mode !== 'home') continue; const d = Math.min(stDist(st, p), st.hz.kind === 'glass' ? Math.hypot(p.x - st.x - 2.05, p.z - st.z - .2) - .9 : 9); if (d < nd) { nd = d; near = st; } }
  if (G.near?.hz && G.near !== near && near && G.near.mode === 'home' && stDist(G.near, p) < .95 && stDist(G.near, p) - nd < .25) near = G.near;
  if (near !== G.near) { G.near = near; if (near) drawAsk(near); }
  $('ask').hidden = !near;
  for (const st of stations) if (st.hz) { if (G.busy?.st !== st) st.hz.left -= dt * (st === near ? .4 : 1); if (st.hz.left <= 0) { accident(st); if (!G.on) return; } }
}
let prev = 0, t = 0;
function frame(now) {
  const dt = Math.min(.05, (now - prev) / 1000 || 0); prev = now; const stop = !$('paused').hidden; if (!stop) step(dt); renderer.render(scene, camera); requestAnimationFrame(frame);
}
function step(dt) {
  t += dt; if (G.on) update(dt);
  let tag = false;
  for (const st of stations) { if (G.on || st.mode !== 'follow') escort(st, dt); pose(st, t, dt); if (st.mode === 'follow' && st.hz) tag = true; }
  stepBits(dt); moveCamera(dt, t); camera.updateMatrixWorld();
  for (const st of stations) if (st.hz && G.on) { const q = st.s.g.position, f = st.hz.left / st.hz.ttl; placeMark(st.el, q.x, st.hz.kind === 'glass' ? 1.85 : 2.4, q.z, st.el.offsetWidth / 2 + 4); st.el.classList.remove('reply'); st.el.style.setProperty('--p', f * 100); st.el.style.setProperty('--c', f > .55 ? '#6f8f5a' : f > .28 ? '#d9992b' : '#c8232c'); st.el.classList.toggle('near', st === G.near); } else if (st.say > 0 && G.on) { st.say -= dt; st.el.classList.remove('near'); st.el.classList.add('reply'); const q = st.s.g.position; placeMark(st.el, q.x, 2.4, q.z, 40); } else st.el.hidden = true;
  if (tag && G.on) placeMark(sinkTag, SINK.x, 2.1, -5.3, 60); else sinkTag.hidden = true;
}

/* ───────── 입력 ───────── */
const KEY = { KeyW: 'w', ArrowUp: 'w', KeyS: 's', ArrowDown: 's', KeyA: 'a', ArrowLeft: 'a', KeyD: 'd', ArrowRight: 'd' };
const pauseGame = () => { if (G.on && $('paused').hidden) { keys.clear(); show('paused'); } };
addEventListener('keydown', e => {
  if (!G.on) return;
  if (e.code === 'Escape' || e.code === 'KeyP') { if (e.repeat) return; $('paused').hidden ? pauseGame() : show(null); return; }
  if (!$('paused').hidden) return;
  if (KEY[e.code]) { keys.add(KEY[e.code]); e.preventDefault(); }
  const n = /^(?:Digit|Numpad)([123])$/.exec(e.code); if (n && !e.repeat) choose(n[1] - 1);
});
addEventListener('keyup', e => keys.delete(KEY[e.code]));
addEventListener('blur', () => keys.clear());
document.addEventListener('visibilitychange', () => document.hidden && pauseGame());
const ray = new THREE.Raycaster(), ground = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
$('view').addEventListener('pointerdown', e => {
  if (!G.on || G.busy || !$('paused').hidden) return;
  ray.setFromCamera(new THREE.Vector2(e.clientX / vw * 2 - 1, 1 - e.clientY / vh * 2), camera); if (!ray.ray.intersectPlane(ground, v)) return;
  const at = { x: v.x, z: v.z }, st = stations.find(s => s.hz && s.mode === 'home' && stDist(s, at) < .1); if (st) return goStation(st);
  const goal = nearCell(at.x, at.z); path = findPath(player.g.position, (x, z, c) => c === goal);
});
$('start').onclick = $('start2').onclick = () => start(1);
$('learn').onclick = () => show('rules'); $('back').onclick = () => show('title');
$('pause').onclick = pauseGame; $('resume').onclick = () => show(null);
const goHome = () => { G.on = false; stations.forEach(resetStation); $('hud').hidden = $('ask').hidden = true; $('best').textContent = store.get() ? `최고 기록 ${store.get().toLocaleString('ko-KR')}점` : ''; show('title'); };
$('quit').onclick = $('home').onclick = goHome;
$('next').onclick = () => start(G.period + 1); $('again').onclick = () => start(G.period);
$('mute').onclick = () => { muted = !muted; $('mute').textContent = muted ? '소리 켜기' : '소리 끄기'; $('mute').ariaPressed = muted; };
$('ruleList').innerHTML = KINDS.map(k => `<li><b>${HAZARDS[k].rule}</b><span>${HAZARDS[k].why}</span></li>`).join('');

player.g.position.set(-2.5, 0, .8); goHome(); requestAnimationFrame(frame);
window.labGame = { G, stations, player, goStation, choose, step, start }; // 점검용
}
