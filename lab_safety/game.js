{
const $ = id => document.getElementById(id);
const rand = (a, b) => a + Math.random() * (b - a);
const pick = a => a[Math.floor(Math.random() * a.length)];
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const shuffle = a => { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;

/* ───────── 안전수칙 데이터: 위험을 추가하려면 여기에 넣고 pose()에 동작을 더하면 된다 ───────── */
const HAZARDS = {
  goggles: { ttl: 18, see: '보안경을 벗고 실험하고 있어요',
    right: '보안경을 다시 쓰게 하기',
    wrong: [['눈을 가늘게 뜨라고 하기', '눈을 가늘게 떠도 튀는 약품은 막지 못해요.'], ['잠깐이니 그냥 두기', '사고는 잠깐 사이에 일어나요.'], ['한 걸음 떨어져서 하게 하기', '조금 떨어져도 약품이나 유리 조각이 튈 수 있어요.']],
    rule: '실험하는 동안에는 보안경을 벗지 않는다', why: '튀어 오른 약품이나 유리 조각이 눈에 들어갈 수 있어요.', accident: '약품이 눈에 튀었어요!' },
  tube: { ttl: 14, see: '가열한 시험관 입구가 친구를 향해 있어요',
    right: '입구를 사람이 없는 쪽으로 돌리기',
    wrong: [['손가락으로 입구 막기', '입구를 막으면 안쪽 압력이 높아져 더 위험해요.'], ['입구를 들여다보며 확인하기', '끓는 액체가 얼굴로 튈 수 있어요.'], ['불을 더 세게 해서 빨리 끝내기', '갑자기 끓어올라 액체가 튀어나올 수 있어요.']],
    rule: '가열하는 시험관 입구는 사람이 없는 쪽을 향하게 한다', why: '갑자기 끓은 액체가 입구로 튀어나올 수 있어요.', accident: '끓던 액체가 튀어나왔어요!' },
  lamp: { ttl: 12, see: '알코올램프를 입으로 불어 끄려고 해요',
    right: '뚜껑을 옆에서 덮어 끄기',
    wrong: [['더 세게 한 번에 불게 하기', '불꽃이 번지거나 램프 안으로 들어갈 수 있어요.'], ['램프를 흔들어 끄기', '알코올이 쏟아져 불이 번질 수 있어요.'], ['다 탈 때까지 그냥 두기', '불을 켠 채로 두면 화재 위험이 커요.']],
    rule: '알코올램프는 뚜껑을 덮어서 끈다', why: '입으로 불면 불꽃이 번지거나 램프 안의 알코올에 불이 붙을 수 있어요.', accident: '책상에 불이 번졌어요!' },
  chem: { ttl: 11, see: '손에 약품이 튀었어요',
    right: '세척대로 데려가 흐르는 물에 씻기',
    wrong: [['휴지로 닦고 계속하게 하기', '닦기만 하면 피부에 약품이 남아요.'], ['다른 약품으로 중화하기', '중화하면서 열이 나 더 다칠 수 있어요.'], ['장갑을 끼워 가리기', '약품이 장갑 안에 갇혀 피부에 더 오래 닿아요.']],
    rule: '약품이 피부에 묻으면 곧바로 흐르는 물에 충분히 씻는다', why: '약품이 닿아 있는 시간이 길수록 더 많이 다쳐요. 씻은 뒤에는 선생님께 알려요.', accident: '손의 상처가 심해졌어요!' },
  glass: { ttl: 16, see: '깨진 유리를 맨손으로 주우려고 해요',
    right: '물러나게 하고 빗자루로 쓸기',
    wrong: [['큰 조각부터 손으로 줍기', '큰 조각도 날카로워 손을 베일 수 있어요.'], ['발로 책상 밑에 밀어 두기', '다른 사람이 밟거나 다칠 수 있어요.'], ['일반 쓰레기통에 바로 버리기', '치우는 사람이 다칠 수 있어 따로 모아야 해요.']],
    rule: '깨진 유리는 맨손으로 만지지 않고 빗자루와 쓰레받기로 치운다', why: '작은 조각에도 깊이 베일 수 있어요. 모은 유리는 따로 버려요.', accident: '유리에 손을 베였어요!' }
};
const KINDS = Object.keys(HAZARDS), ROUND = 90, LIVES = 5;

/* ───────── 화면과 빛 ───────── */
const renderer = new THREE.WebGLRenderer({ canvas: $('view'), antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const scene = new THREE.Scene();
scene.background = new THREE.Color('#0f4f57');
const camera = new THREE.PerspectiveCamera(32, 1, 1, 120);
scene.add(new THREE.HemisphereLight('#fff6e2', '#4f8f92', 1.7));
const sun = new THREE.DirectionalLight('#ffe9c0', 2.5);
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
add(room, box(17, .6, 13), '#c98b4b', 0, -.32, 0);
for (let i = 0; i < 16; i++) for (let j = 0; j < 4; j++)
  add(room, box(.97, .06, 2.96), pick(['#f3c887', '#eebd78', '#f7d398', '#eac080']), -7.5 + i, 0, -4.5 + j * 3 + (i % 2 ? .02 : -.02)).castShadow = false;
add(room, box(17, 4.6, .4), '#6fc6c0', 0, 2.1, -6.3);
add(room, box(17, 1.2, .5), '#3e9d9b', 0, .55, -6.25);
add(room, box(.4, 4.6, 13), '#86d2cb', -8.3, 2.1, 0);
add(room, box(.5, 1.2, 13), '#4aa9a5', -8.25, .55, 0);
add(room, box(.4, .5, 13), '#4aa9a5', 8.3, .1, 0);
// 칠판
add(room, box(5.4, 2, .14), '#a5683a', -3.7, 2.95, -6.05);
add(room, box(5.1, 1.7, .16), '#23565a', -3.7, 2.95, -6.03);
{ const c = document.createElement('canvas'); c.width = 1024; c.height = 340;
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const draw = () => { const g = c.getContext('2d'); g.clearRect(0, 0, 1024, 340); g.fillStyle = '#fff7df'; g.textAlign = 'center';
    g.font = '110px Jua, "Malgun Gothic", sans-serif'; g.fillText('안전이 먼저!', 512, 150);
    g.font = '58px Jua, "Malgun Gothic", sans-serif'; g.fillStyle = '#ffd873'; g.fillText('보안경 · 실험복 · 정리 정돈', 512, 255); t.needsUpdate = true; };
  draw(); document.fonts?.load('110px Jua', '안전이먼저').then(draw, () => {});
  const p = new THREE.Mesh(new THREE.PlaneGeometry(5, 1.66), new THREE.MeshBasicMaterial({ map: t, transparent: true })); p.position.set(-3.7, 2.95, -5.93); room.add(p); }
// 왼쪽 벽 창문
for (const z of [-3, 1.2]) {
  add(room, box(.2, 2.1, 2.7), '#fff4da', -8.08, 2.7, z);
  add(room, box(.22, 1.8, 2.4), glow('#bfeaf5'), -8.05, 2.7, z).castShadow = false;
  add(room, box(.26, 1.8, .12), '#fff4da', -8.02, 2.7, z);
  add(room, box(.5, .12, 2.9), '#fff4da', -7.95, 1.6, z);
}
// 뒤쪽 수납장
for (let i = 0; i < 7; i++) {
  const x = -6.9 + i * 1.75; if (i === 6) continue;
  add(room, box(1.7, .95, 1), '#fff1d2', x, .5, -5.55);
  add(room, box(1.4, .7, .06), '#f6c667', x, .5, -5.03);
  add(room, box(.3, .07, .08), '#a5683a', x, .72, -4.98);
}
add(room, box(10.6, .12, 1.1), '#345a60', -2.5, 1.02, -5.53);
// 약품 병
[['#ef6a48', -6.9], ['#ffd05a', -6.45], ['#7a68c8', -6.05], ['#3fa7d6', -4.9], ['#ef8fa8', -4.5]].forEach(([c, x], i) => {
  add(room, cyl(.15, .17, .36, 6), c, x, 1.26, -5.6); add(room, cyl(.07, .07, .16, 6), '#fff1d2', x, 1.5, -5.6);
});
{ const m = group(room, 1.4, 1.08, -5.55); // 현미경
  add(m, box(.5, .1, .5), '#173b40', 0, .05); add(m, box(.12, .6, .14), '#173b40', 0, .35, -.18); const t = add(m, cyl(.09, .09, .55, 6), '#f4f0e4', 0, .55, .02); t.rotation.x = .35; add(m, box(.34, .05, .3), '#54747a', 0, .28, .02); }
// 화분
for (const [x, z] of [[-7.4, 5.2], [7.5, 5.3]]) { const g = group(room, x, 0, z);
  add(g, cyl(.38, .28, .55, 6), '#e2734c', 0, .3); for (let i = 0; i < 6; i++) { const l = add(g, new THREE.ConeGeometry(.2, .95, 4), i % 2 ? '#4a9d5b' : '#67b868', Math.cos(i) * .16, .95, Math.sin(i) * .16); l.rotation.set(Math.sin(i * 1.05) * .5, 0, -Math.cos(i * 1.05) * .5); } }
// 소화기
{ const g = group(room, 3.05, 0, -5.8); add(g, cyl(.2, .2, .75, 8), '#e23f2a', 0, .5); add(g, cyl(.08, .2, .14, 8), '#e23f2a', 0, .94); add(g, box(.3, .08, .1), '#173b40', .05, 1.05); }
// 세척대
const SINK = new THREE.Vector3(5.7, 0, -5.3), sink = group(room, SINK.x, 0, -5.5), water = [];
add(sink, box(3.4, .95, 1.1), '#4c9ed2', 0, .5); add(sink, box(3.6, .14, 1.2), '#f7fafa', 0, 1.02);
for (const x of [-.8, .8]) { add(sink, box(1.1, .04, .7), '#9ed3e6', x, 1.1, .05); add(sink, cyl(.06, .06, .55, 6), '#a9bcc0', x, 1.35, -.35); add(sink, box(.1, .1, .45), '#a9bcc0', x, 1.62, -.16);
  const w = add(sink, cyl(.05, .08, .5, 5), glassy('#8fe0ff', .85), x, 1.35, .04); w.visible = false; water.push(w); }
add(room, box(2.6, 1.3, .1), '#f7fafa', 5.7, 2.95, -6.05);
for (const x of [5.1, 5.7, 6.3]) { const d = add(room, new THREE.OctahedronGeometry(.25), '#2f8fd0', x, 2.85, -5.95); d.scale.set(.8, 1.3, .4); }

/* ───────── 사람 ───────── */
function person({ coat, hair, skin = '#f3c19a', pants = '#3b5670', style = 0, vest }) {
  const g = new THREE.Group(), p = { g, walk: 0 };
  p.legs = [-1, 1].map(s => { const l = group(g, s * .15, .55); add(l, box(.2, .5, .24), pants, 0, -.24); add(l, box(.22, .12, .36), '#263f44', 0, -.48, .05); return l; });
  p.top = group(g, 0, .5);
  add(p.top, cyl(.26, .4, .78, 7), coat, 0, .36);
  if (vest) { add(p.top, cyl(.29, .39, .5, 7), vest, 0, .47); add(p.top, cyl(.36, .375, .09, 7), '#fff3b8', 0, .38); }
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
  p.mouth = add(p.head, box(.1, .03, .03), '#a84c3c', 0, -.16, .335);
  p.goggles = group(p.head, 0, 0, .03);
  for (const s of [-1, 1]) { add(p.goggles, box(.27, .2, .07), '#2b7fb8', s * .145, 0, .36); add(p.goggles, box(.2, .13, .09), '#c9f3ff', s * .145, 0, .365); add(p.goggles, box(.04, .1, .42), '#2b7fb8', s * .36, 0, .14); add(p.goggles, box(.05, .08, .03), '#1d2f33', s * .135, -.005, .415); }
  scene.add(g); return p;
}
function stride(p, dt, moving) {
  p.walk = moving ? p.walk + dt * 11 : 0;
  const s = Math.sin(p.walk) * .7; p.legs[0].rotation.x = s; p.legs[1].rotation.x = -s; p.g.position.y = moving ? Math.abs(Math.sin(p.walk)) * .06 : 0;
  return s;
}

/* ───────── 실험대 6개 ───────── */
const LOOKS = [
  { hair: '#4b2c20', pants: '#e2734c', style: 1 }, { hair: '#1f2a33', pants: '#3b5670', style: 0 }, { hair: '#8a4a25', pants: '#7a68c8', style: 2, skin: '#e0a479' },
  { hair: '#2a2024', pants: '#c94f6d', style: 3, skin: '#f6cda9' }, { hair: '#5b3a1e', pants: '#2f8f8b', style: 0, skin: '#c98a5e' }, { hair: '#26313d', pants: '#d79a2b', style: 1 }];
const stations = LOOKS.map((look, i) => {
  const x = [-5, 0, 5][i % 3], z = i < 3 ? -1.2 : 3.2, d = group(scene, x, 0, z);
  add(d, box(3, .14, 1.15), '#2f5c63', 0, .93); add(d, box(2.7, .16, .95), '#fff1d2', 0, .8);
  for (const a of [-1, 1]) add(d, box(.2, .8, .95), '#f1dbb0', a * 1.25, .4);
  add(d, box(2.3, .4, .08), '#f6c667', 0, .55, .4);
  // 알코올램프
  const lamp = group(d, -.1, 1, .12);
  add(lamp, cyl(.12, .2, .2, 7), glassy('#a88be0', .8), 0, .1); add(lamp, cyl(.06, .08, .1, 6), '#f4f0e4', 0, .24);
  const flame = group(lamp, 0, .28); add(flame, new THREE.ConeGeometry(.1, .32, 5), glow('#ff8b2b'), 0, .15).castShadow = false; add(flame, new THREE.ConeGeometry(.05, .18, 5), glow('#ffe27a'), 0, .1, .05).castShadow = false;
  const cap = add(lamp, cyl(.1, .13, .2, 7), '#f4f0e4', .42, .1, .1);
  // 플라스크
  const col = ['#ef6a48', '#3fa7d6', '#ffc53d', '#7a68c8', '#ef8fa8', '#49b8a5'][i], fl = group(d, .72, 1, 0);
  add(fl, new THREE.ConeGeometry(.29, .5, 7, 1), glassy('#e6fbff', .4), 0, .27); add(fl, cyl(.17, .27, .2, 7), col, 0, .12); add(fl, cyl(.07, .08, .24, 6), glassy('#e6fbff', .6), 0, .52);
  // 시험관대
  const rack = group(d, -1, 1, 0); add(rack, box(.62, .07, .22), '#c98b4b', 0, .22); add(rack, box(.62, .06, .26), '#c98b4b', 0, .03);
  for (const s of [-1, 1]) add(rack, box(.05, .26, .22), '#a5683a', s * .3, .13);
  for (let k = 0; k < 3; k++) { add(rack, cyl(.05, .05, .36, 6), glassy('#e6fbff', .5), -.18 + k * .18, .26); add(rack, cyl(.045, .04, .15, 6), ['#ef6a48', '#ffc53d', '#3fa7d6'][(k + i) % 3], -.18 + k * .18, .16); }
  // 손에 드는 시험관
  const s = person({ coat: '#fbfaf3', ...look });
  const tube = group(s.arms[1], .03, -.52, 0); add(tube, cyl(.065, .055, .5, 6), glassy('#e6fbff', .6), 0, -.18); add(tube, cyl(.05, .05, .24, 6), '#ff5b3b', 0, -.1); tube.visible = false;
  const stain = add(s.arms[1], ico(.16), glow('#9be03f'), .03, -.48, .02); stain.visible = false;
  // 깨진 유리
  const shards = group(scene, x + 2.05, .05, z + .45); for (let k = 0; k < 9; k++) { const t = add(shards, new THREE.TetrahedronGeometry(rand(.09, .2)), mat('#c9f3ff', { emissive: '#5fb4c8', emissiveIntensity: .3 }), rand(-.45, .45), .04, rand(-.3, .3)); t.scale.y = .35; t.rotation.y = rand(0, 6); } shards.visible = false;
  const home = new THREE.Vector3(x, 0, z - 1); s.g.position.copy(home);
  const el = document.createElement('button'); el.className = 'mark'; el.innerHTML = '<span>!</span>'; el.hidden = true; $('marks').append(el);
  const st = { i, x, z, d, s, lamp, flame, cap, fl, tube, stain, shards, home, el, mode: 'home', hz: null, cool: 0, fire: 0, seed: rand(0, 9), path: [] };
  el.onclick = () => goStation(st);
  return st;
});
const sinkTag = document.createElement('div'); sinkTag.className = 'mark sink'; sinkTag.textContent = '세척대로!'; sinkTag.hidden = true; $('marks').append(sinkTag);

const player = person({ coat: '#fbfaf3', vest: '#f0522b', hair: '#2a2024', pants: '#173b40' });
const ring = new THREE.Mesh(new THREE.RingGeometry(.52, .66, 20), new THREE.MeshBasicMaterial({ color: '#fff', transparent: true, opacity: .75 })); ring.rotation.x = -Math.PI / 2; ring.position.y = .06; player.g.add(ring);
const broom = group(player.arms[1], .03, -.45); add(broom, cyl(.03, .03, 1, 5), '#a5683a', 0, .05); add(broom, box(.36, .22, .12), '#ffd05a', 0, -.5); broom.visible = false;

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
const SFX = { alert: () => beep([[620, 0, .12], [820, .11, .16]]), good: () => beep([[523, 0, .12], [659, .09, .12], [784, .18, .25]]), wrong: () => beep([[210, 0, .22]], 'square', .06), boom: () => beep([[130, 0, .4], [82, .08, .6]], 'sawtooth', .14), tick: () => beep([[980, 0, .05]], 'sine', .07), end: () => beep([[523, 0, .2], [659, .16, .2], [784, .32, .2], [1046, .48, .5]]) };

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
function show(id) { SCREENS.forEach(s => $(s).hidden = s !== id); $(id || 'view').querySelector?.('.main')?.focus({ preventScroll: true }); }
const HEART = '<path d="M12 21 3 12V6l4-3 5 4 5-4 4 3v6z"/>', STAR = '<path d="m12 2 3 7 7 .6-5.3 4.7L18.400 22 12 17.800 5.600 22l1.700-7.700L2 9.600 9 9z"/>';
const icons = (path, n, of) => Array.from({ length: of }, (_, i) => `<svg viewBox="0 0 24 24" class="${i < n ? '' : 'off'}">${path}</svg>`).join('');
let toastT;
function toast(msg, kind = '', ms = 2400) { const t = $('toast'); t.textContent = msg; t.className = 'on ' + kind; clearTimeout(toastT); toastT = setTimeout(() => t.className = '', ms); }
function hud() {
  $('hearts').innerHTML = icons(HEART, G.lives, LIVES); $('hearts').ariaLabel = `남은 안전도 ${G.lives}`;
  $('score').textContent = G.score.toLocaleString('ko-KR'); $('combo').textContent = G.combo > 1 ? `${G.combo}연속` : '';
  $('periodName').textContent = `${G.period}교시`;
}
function resetStation(s) { s.mode = 'home'; s.hz = null; s.cool = 0; s.fire = 0; s.path = []; s.s.g.position.copy(s.home); s.s.g.rotation.y = 0; s.el.hidden = true; }
function start(period) {
  Object.assign(G, { on: true, period, time: ROUND, lives: LIVES, score: 0, combo: 0, spawn: 1.2, busy: null, near: null, last: null, trail: [], log: Object.fromEntries(KINDS.map(k => [k, { ok: 0, bad: 0, acc: 0 }])) });
  stations.forEach(resetStation); path = []; keys.clear(); player.g.position.set(-2.5, 0, .8); $('ask').hidden = true; sinkTag.hidden = true; broom.visible = false;
  show(null); $('hud').hidden = false; $('clock').className = ''; hud(); toast('위험한 행동을 찾아 다가가세요!'); beep([[392, 0, .15], [523, .14, .3]]);
}
function spawn() {
  const active = stations.filter(s => s.hz), t = 1 - G.time / ROUND, max = 2 + (t > .3) + (t > .65) + (G.period > 2);
  if (active.length >= max) return;
  const open = stations.filter(s => !s.hz && s.mode === 'home' && s.cool <= 0); if (!open.length) return;
  const kinds = KINDS.filter(k => k !== G.last && !(k === 'chem' && active.some(s => s.hz.kind === 'chem')));
  // 아직 안 나온 위험을 먼저 보여 준다
  const seen = k => G.log[k].seen, fresh = kinds.filter(k => !seen(k)), kind = pick(fresh.length ? fresh : kinds), h = HAZARDS[kind], st = pick(open);
  const ttl = h.ttl * Math.max(.65, 1 - .1 * (G.period - 1)); G.last = kind; G.log[kind].seen = true;
  st.hz = { kind, ttl, left: ttl, opts: shuffle([{ t: h.right, ok: true }, ...shuffle([...h.wrong]).slice(0, 2).map(([t, no]) => ({ t, no }))]) };
  st.el.ariaLabel = '위험: ' + h.see; SFX.alert();
  if (kind === 'glass') puff({ x: st.x + 2.05, y: .3, z: st.z + .45 }, ['#c9f3ff', '#ffffff'], 8);
  if (kind === 'chem') puff({ x: st.x + .3, y: 1.3, z: st.z - .6 }, ['#9be03f'], 9);
}
function choose(n) {
  const st = G.near, o = st?.hz?.opts[n]; if (!G.on || !o || o.off || G.busy) return;
  const k = st.hz.kind;
  if (!o.ok) { o.off = true; G.combo = 0; G.log[k].bad++; st.hz.left -= st.hz.ttl * .25; toast(o.no, 'bad', 3200); SFX.wrong(); drawAsk(st); hud(); return; }
  path = []; $('ask').hidden = true;
  if (k === 'chem') { st.mode = 'follow'; st.hz.left = st.hz.ttl = 15; G.trail = [player.g.position.clone()]; toast('학생이 따라와요. 세척대로 가세요!', 'good'); beep([[523, 0, .12], [659, .1, .2]]); return; }
  G.busy = { st, t: 0, len: k === 'glass' ? 1.1 : .7 }; broom.visible = k === 'glass';
}
function solve(st) {
  const h = st.hz, bonus = Math.round(100 * clamp(h.left / h.ttl, 0, 1)); G.combo++;
  G.score += Math.round((100 + bonus) * (1 + Math.min(G.combo - 1, 10) * .1)); G.log[h.kind].ok++;
  st.hz = null; st.cool = 4; puff({ x: st.s.g.position.x, y: 2.1, z: st.s.g.position.z }, ['#ffd05a', '#fff', '#6fc6c0'], 12, { up: 4, spread: 2 }); SFX.good(); hud();
}
function accident(st) {
  const k = st.hz.kind, h = HAZARDS[k]; G.log[k].acc++; G.lives--; G.combo = 0; st.hz = null; st.cool = 7; G.shake = calm ? 0 : .5;
  if (G.busy?.st === st) { G.busy = null; broom.visible = false; }
  if (st.mode === 'follow') { st.mode = 'return'; st.path = findPath(st.s.g.position, (x, z) => stDist(st, { x, z }) < .7); }
  st.fire = k === 'lamp' ? 5 : 0; const at = { x: st.x, y: 1.4, z: st.z };
  puff(at, k === 'lamp' ? ['#ff8b2b', '#ffd05a', '#e23f2a'] : k === 'glass' ? ['#c9f3ff'] : ['#9be03f', '#ff5b3b'], 16, { up: 5, spread: 2.6, size: .16 });
  puff(at, ['#56696c', '#7d8f90', '#a7b4b2'], 12, { up: 1.6, spread: .7, size: .24, life: 2.2, grav: -.3, grow: 1.5 });
  toast(h.accident, 'bad', 3000); SFX.boom(); $('flash').className = 'on'; setTimeout(() => $('flash').className = '', 90); hud();
  if (G.lives <= 0) finish(false);
}
function finish(win) {
  G.on = false; $('hud').hidden = true; $('ask').hidden = true; sinkTag.hidden = true; stations.forEach(s => s.el.hidden = true); G.near = null; G.busy = null; broom.visible = false;
  const acc = LIVES - G.lives, stars = !win ? 0 : acc === 0 ? 3 : acc < 3 ? 2 : 1, best = store.get(); if (G.score > best) store.set(G.score);
  if (win) SFX.end(); $('toast').className = '';
  $('repTitle').textContent = win ? (acc ? '수업을 끝까지 지켰어요' : '오늘도 무사히!') : '수업이 중단됐어요';
  $('repSum').textContent = `${G.period}교시 점수 ${G.score.toLocaleString('ko-KR')}점, 사고 ${acc}건${G.score > best && G.score ? ' · 최고 기록!' : ` · 최고 ${best.toLocaleString('ko-KR')}점`}`;
  $('stars').innerHTML = icons(STAR, stars, 3); $('stars').ariaLabel = `별 3개 중 ${stars}개`;
  const order = [...KINDS].sort((a, b) => (G.log[b].acc * 3 + G.log[b].bad) - (G.log[a].acc * 3 + G.log[a].bad));
  $('repList').innerHTML = order.map(k => { const l = G.log[k], bad = l.acc + l.bad;
    return `<li><b>${HAZARDS[k].rule}</b><span>${bad ? `<em>사고 ${l.acc}건, 잘못된 조치 ${l.bad}번.</em> ${HAZARDS[k].why}` : l.ok ? `<em class="ok">${l.ok}번 모두 바르게 막았어요.</em>` : '이번 수업에는 해결할 일이 없었어요.'}</span></li>`; }).join('');
  $('next').hidden = !win; $('next').className = win ? 'main' : ''; $('again').className = win ? '' : 'main'; setTimeout(() => { if (!G.on) show('report'); $('report').scrollTop = 0; }, win ? 300 : 1100);
}
function drawAsk(st) {
  $('askTitle').textContent = HAZARDS[st.hz.kind].see;
  $('choices').innerHTML = st.hz.opts.map((o, i) => `<button id="opt${i}" ${o.off ? 'disabled' : ''}><b>${i + 1}</b>${o.t}</button>`).join('');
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
    if (Math.hypot(p.x - SINK.x, p.z + 4.5) < 1.7) { st.mode = 'wash'; st.wash = 1.8; st.path = [{ x: SINK.x + .8, z: -4.55 }]; toast('흐르는 물에 충분히 씻어요', 'good'); solve(st); }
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
function moveCamera(dt, t) {
  const p = player.g.position, title = !$('title').hidden, wide = vw > 900, half = Math.tan(camera.fov * Math.PI / 360) * camera.aspect * dist, lim = Math.max(0, 9 - half);
  const tx = title && wide ? -4.2 : narrow && !title ? clamp(p.x, -lim, lim) : 0, tz = !title && !$('ask').hidden && vh < 700 ? .6 : title && !wide ? 3.2 : .2;
  look.x += (tx - look.x) * Math.min(1, dt * 4); look.z += (tz - look.z) * Math.min(1, dt * 3);
  G.shake = Math.max(0, G.shake - dt); const q = G.shake * .5, a = title && !calm ? Math.sin(t * .25) * .06 : 0;
  camera.position.set(look.x + Math.sin(a) * dist + rand(-q, q), look.y + dist * .74 + rand(-q, q), look.z + dist * .67); camera.lookAt(look);
}
function placeMark(el, x, y, z, half = 30) { v.set(x, y, z).project(camera); const bottom = $('ask').hidden ? 40 : $('ask').offsetHeight + 46; el.hidden = false; el.style.transform = `translate(${clamp((v.x + 1) / 2 * vw, half, vw - half)}px,${clamp((1 - v.y) / 2 * vh, 110, vh - bottom)}px)`; }

/* ───────── 매 프레임 ───────── */
function update(dt) {
  const p = player.g.position; let moving = false, held = 0;
  const before = Math.ceil(G.time); G.time -= dt; const sec = Math.max(0, Math.ceil(G.time));
  if (sec !== before) { if (sec <= 10 && sec > 0) SFX.tick(); $('clock').className = sec <= 10 ? 'late' : ''; }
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
  $('ask').hidden = !near || !!G.busy;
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
  for (const st of stations) if (st.hz && G.on) { const q = st.s.g.position, f = st.hz.left / st.hz.ttl; placeMark(st.el, q.x, st.hz.kind === 'glass' ? 2.3 : 2.75, q.z); st.el.style.setProperty('--p', f * 100); st.el.style.setProperty('--c', f > .55 ? '#c77700' : f > .28 ? '#e8590c' : '#d11f1f'); st.el.classList.toggle('near', st === G.near); } else st.el.hidden = true;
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
$('mute').onclick = () => { muted = !muted; $('mute').textContent = muted ? '소리 끔' : '소리 켬'; $('mute').ariaPressed = muted; };
$('ruleList').innerHTML = KINDS.map(k => `<li><b>${HAZARDS[k].rule}</b><span>${HAZARDS[k].why}</span></li>`).join('');

player.g.position.set(-2.5, 0, .8); goHome(); requestAnimationFrame(frame);
window.labGame = { G, stations, player, goStation, choose, step, start }; // 점검용
}
