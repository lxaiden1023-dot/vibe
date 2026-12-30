'use strict';
{
const $ = id => document.getElementById(id);
const cv = $('c'), g = cv.getContext('2d', {alpha: false});
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const rnd = (a, b) => a + Math.random() * (b - a), pick = a => a[Math.random() * a.length | 0];
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
const won = n => Math.round(n).toLocaleString('ko-KR') + '원';
const FONT = "'Black Han Sans','Apple SD Gothic Neo',sans-serif";

/* ---------- 튜닝 값 (난이도는 여기서 조절) ---------- */
const SEG = 200, DRAW = 130, ROAD = 1300, PZ = 900, CAMH = 1000;
const CRUISE = 6200, FAST = 8200, SLOW = 3000, BOOST = 12500;
const START_BOWLS = 6, MAX_BOWLS = 30, FALL_AT = 0.5, LEG = 135000;
const LANES = [-850, 0, 850], LANE_V = [3700, 3300, 2900];

const PLACES = ['PC방 27번 자리', '한강 돗자리 (파란 거)', '옥상 낚시터', '1104호 (아기 자요, 벨 X)', '결혼식장 신부 대기실', '찜질방 불가마 안', '회의 중인 회의실', '버스 정류장 세 번째 분', '놀이터 미끄럼틀 위', '독서실 (조용히)', '헬스장 (비밀임)', '옆 가게 중국집'];
const THANKS = ['"왜 머리에 이고 오세요?"', '"단무지 많이 주셨죠?"', '"면이 좀 불었는데…"', '"저 짬뽕 시켰는데요."', '"와, 진짜 왔네."', '"그릇은 문 앞에 둘게요."'];
const UPS = [
  {id: 'neck', name: '강철 목', d: '탑이 덜 기울어요'},
  {id: 'boost', name: '로켓 부스터', d: '부스터가 오래가요'},
  {id: 'spring', name: '스프링 안장', d: '충격에 덜 쏟아요'},
  {id: 'magnet', name: '자석 헬멧', d: '동전이 끌려와요'}];
const COST = [4000, 9000, 18000, 32000, 50000];

let save = {money: 0, best: 0, up: {}, mute: false, runs: 0};
try { const s = JSON.parse(localStorage.getItem('delivery-chaos') || '{}'); save = {...save, ...s, up: {...s.up}}; } catch {}
const store = () => { try { localStorage.setItem('delivery-chaos', JSON.stringify(save)); } catch {} };
const lv = id => save.up[id] || 0;

/* ---------- 소리 ---------- */
let ac, master, eng, engG, musicT = 0, beat = 0;
function audio() {
  if (ac) { if (ac.state !== 'running') ac.resume().catch(() => {}); return; }
  try {
    ac = new (window.AudioContext || window.webkitAudioContext)();
    master = ac.createGain(); master.gain.value = save.mute ? 0 : .5; master.connect(ac.destination);
    eng = ac.createOscillator(); eng.type = 'sawtooth'; engG = ac.createGain(); engG.gain.value = 0;
    const f = ac.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 380;
    eng.connect(f).connect(engG).connect(master); eng.start();
  } catch { ac = null; }
}
function tone(f, d, type = 'square', vol = .15, to = f, at = 0) {
  if (!ac) return;
  const t = Math.max(ac.currentTime, at), o = ac.createOscillator(), a = ac.createGain();
  o.type = type; o.frequency.setValueAtTime(f, t); o.frequency.exponentialRampToValueAtTime(Math.max(20, to), t + d);
  a.gain.setValueAtTime(vol, t); a.gain.exponentialRampToValueAtTime(.001, t + d);
  o.connect(a).connect(master); o.start(t); o.stop(t + d + .02);
}
let nbuf;
function noise(d, vol = .3, freq = 1200, at = 0) {
  if (!ac) return;
  if (!nbuf) { nbuf = ac.createBuffer(1, ac.sampleRate, ac.sampleRate); const b = nbuf.getChannelData(0); for (let i = 0; i < b.length; i++) b[i] = Math.random() * 2 - 1; }
  const t = Math.max(ac.currentTime, at), s = ac.createBufferSource(), f = ac.createBiquadFilter(), a = ac.createGain();
  s.buffer = nbuf; f.type = 'bandpass'; f.frequency.value = freq;
  a.gain.setValueAtTime(vol, t); a.gain.exponentialRampToValueAtTime(.001, t + d);
  s.connect(f).connect(a).connect(master); s.start(t, Math.random() * .3); s.stop(t + d);
}
const sfx = {
  clink: () => tone(rnd(1500, 2300), .16, 'triangle', .22, 1200),
  coin: () => { tone(990, .07, 'square', .08); tone(1320, .14, 'square', .08, 1320, ac ? ac.currentTime + .06 : 0); },
  crash: () => { noise(.5, .8, 500); tone(180, .4, 'sawtooth', .3, 40); },
  honk: () => { tone(420, .3, 'square', .07); tone(530, .3, 'square', .07); },
  pay: () => [523, 659, 784, 1047].forEach((f, i) => tone(f, .16, 'square', .1, f, ac ? ac.currentTime + i * .08 : 0)),
  sneeze: () => { noise(.35, .7, 1800); tone(700, .25, 'sawtooth', .15, 200); },
  bump: () => tone(110, .16, 'sine', .5, 50),
  over: () => [392, 370, 349, 330].forEach((f, i) => tone(f, i === 3 ? .8 : .25, 'sawtooth', .13, i === 3 ? 250 : f, ac ? ac.currentTime + i * .27 : 0))
};
const LEAD = [69, 0, 72, 74, 76, 0, 74, 72, 69, 0, 67, 69, 72, 69, 67, 64, 69, 0, 72, 74, 76, 79, 76, 74, 72, 74, 72, 69, 67, 0, 69, 0];
const BASS = [45, 52, 45, 52, 41, 48, 43, 50];
const hz = n => 440 * 2 ** ((n - 69) / 12);
function music() { // 뽕짝 루프: 그릇이 높을수록 빨라짐
  if (!ac || ac.state !== 'running' || mode !== 'play') { musicT = 0; return; }
  const step = 60 / (132 + bowls.length * 1.6) / 2;
  if (musicT < ac.currentTime) musicT = ac.currentTime + .04;
  while (musicT < ac.currentTime + .15) {
    const i = beat++ % 32;
    if (LEAD[i]) tone(hz(LEAD[i]), step * .9, 'square', .035, hz(LEAD[i]), musicT);
    if (i % 2 === 0) tone(hz(BASS[(i >> 2) % 8]), step * 1.2, 'triangle', .2, hz(BASS[(i >> 2) % 8]), musicT);
    else noise(.05, .1, 5000, musicT);
    musicT += step;
  }
}

/* ---------- 화면과 스프라이트 ---------- */
let W, H, HZ, PY, S, U; // U: 플레이어 위치에서 월드 1단위의 픽셀 크기
function resize() {
  const d = Math.min(devicePixelRatio || 1, 2);
  W = innerWidth; H = innerHeight; cv.width = W * d; cv.height = H * d; g.setTransform(d, 0, 0, d, 0, 0);
  HZ = H * .4; PY = H * .87; S = (PY - HZ) * PZ / CAMH; U = S / PZ;
}
addEventListener('resize', resize); resize();

function make(w, h, fn) { const c = document.createElement('canvas'); c.width = w; c.height = h; fn(c.getContext('2d'), w, h); return c; }
function rr(x, a, b, w, h, r, fill) { x.beginPath(); x.roundRect(a, b, w, h, r); x.fillStyle = fill; x.fill(); }
function oval(x, a, b, rx, ry, fill) { x.beginPath(); x.ellipse(a, b, rx, ry, 0, 0, 7); x.fillStyle = fill; x.fill(); }

const car = (body, dark, kind) => make(300, kind === 'bus' ? 380 : kind === 'truck' ? 340 : 240, (x, w, h) => {
  oval(x, 150, h - 8, 145, 9, '#2a151055');
  rr(x, 34, h - 52, 46, 48, 10, '#1d1512'); rr(x, 220, h - 52, 46, 48, 10, '#1d1512');
  if (kind === 'car') {
    x.beginPath(); x.moveTo(48, 104); x.quadraticCurveTo(62, 14, 100, 12); x.lineTo(200, 12); x.quadraticCurveTo(238, 14, 252, 104); x.fillStyle = dark; x.fill();
    x.beginPath(); x.moveTo(74, 96); x.quadraticCurveTo(82, 30, 106, 28); x.lineTo(194, 28); x.quadraticCurveTo(218, 30, 226, 96); x.fillStyle = '#3a5560'; x.fill();
    x.beginPath(); x.moveTo(90, 96); x.lineTo(116, 28); x.lineTo(146, 28); x.lineTo(118, 96); x.fillStyle = '#ffffff40'; x.fill();
    if (body === '#ff8a1f') { rr(x, 116, 0, 68, 18, 5, '#fff6dc'); x.fillStyle = '#2a1510'; x.font = '16px ' + FONT; x.textAlign = 'center'; x.fillText('택시', 150, 15); }
  } else {
    rr(x, 18, 6, 264, h - 60, 16, dark); rr(x, 18, 6, 250, h - 60, 16, body);
    if (kind === 'bus') { rr(x, 44, 40, 200, 90, 10, '#3a5560'); rr(x, 60, 14, 168, 22, 4, '#2a1510'); x.fillStyle = '#ffd21f'; x.font = '18px ' + FONT; x.textAlign = 'center'; x.fillText('7016 막히는중', 144, 32); }
    else { x.fillStyle = dark; x.fillRect(141, 14, 5, h - 110); x.font = '40px ' + FONT; x.textAlign = 'center'; x.fillStyle = '#2a1510'; x.fillText('이사', 82, 110); x.fillText('천국', 208, 110); }
  }
  rr(x, 16, h - 142, 268, 104, 22, body); rr(x, 16, h - 72, 268, 34, 14, dark);
  x.fillStyle = '#ffffff55'; x.fillRect(38, h - 138, 224, 6);
  rr(x, 28, h - 120, 48, 28, 8, '#e0241b'); rr(x, 224, h - 120, 48, 28, 8, '#e0241b'); rr(x, 34, h - 116, 18, 10, 4, '#ffb0a0'); rr(x, 230, h - 116, 18, 10, 4, '#ffb0a0');
  rr(x, 108, h - 104, 84, 28, 4, '#fff'); x.fillStyle = '#2a1510'; x.font = '18px ' + FONT; x.textAlign = 'center'; x.fillText('12가 8282', 150, h - 83);
});
let CARS, SIGNS, BOWL, ARCH, COLA, CONE, TREE;
function sprites() {
  CARS = [car('#ff8a1f', '#c95f08', 'car'), car('#f3ede0', '#bdb3a2', 'car'), car('#2f86c4', '#1d5b8c', 'car'), car('#4aa56a', '#2c7446', 'bus'), car('#f7d9a0', '#c79c55', 'truck'), car('#e6699a', '#a83d69', 'car')]
    .map(c => ({c, w: c.height > 300 ? 600 : 520}));
  SIGNS = [['노래방', '#e6386d', '#fff'], ['김밥', '#ffd21f', '#d4231c'], ['PC방', '#2465b0', '#fff'], ['치킨', '#d4231c', '#ffd21f'], ['약국', '#fff6dc', '#d4231c'], ['학원', '#3f8f5a', '#fff'], ['부동산', '#fff', '#2465b0'], ['당구장', '#6d3b8c', '#fff'], ['족발', '#7b3a1d', '#ffd21f'], ['미용실', '#ff9ab8', '#2a1510']]
    .map(([t, bg, fg]) => make(100, 100 * t.length + 24, (x, w, h) => {
      rr(x, 0, 0, w, h, 10, '#2a1510'); rr(x, 5, 5, w - 10, h - 10, 7, bg); x.fillStyle = fg; x.font = '78px ' + FONT; x.textAlign = 'center';
      [...t].forEach((ch, i) => x.fillText(ch, 50, 84 + i * 100, 84));
    }));
  BOWL = make(260, 110, (x) => { // 흰 그릇 + 짜장 + 오이
    x.beginPath(); x.moveTo(14, 32); x.quadraticCurveTo(26, 100, 90, 106); x.lineTo(170, 106); x.quadraticCurveTo(234, 100, 246, 32); x.fillStyle = '#fffaf0'; x.fill();
    x.beginPath(); x.moveTo(170, 106); x.quadraticCurveTo(234, 100, 246, 32); x.lineTo(196, 32); x.quadraticCurveTo(196, 88, 150, 106); x.fillStyle = '#e3d5bd'; x.fill();
    x.strokeStyle = '#d4231c'; x.lineWidth = 9; x.beginPath(); x.moveTo(25, 60); x.quadraticCurveTo(130, 86, 235, 60); x.stroke();
    oval(x, 130, 30, 118, 22, '#fff'); oval(x, 130, 30, 106, 17, '#3b1a0e'); oval(x, 112, 26, 62, 8, '#6b3218');
    x.strokeStyle = '#7bbf4a'; x.lineWidth = 5; for (let i = 0; i < 4; i++) { x.beginPath(); x.moveTo(112 + i * 12, 22); x.lineTo(130 + i * 9, 34); x.stroke(); }
  });
  ARCH = make(900, 150, (x, w, h) => { rr(x, 0, 0, w, h, 20, '#8e120f'); rr(x, 8, 8, w - 16, h - 16, 14, '#d4231c'); x.fillStyle = '#ffd21f'; x.font = '100px ' + FONT; x.textAlign = 'center'; x.fillText('여기예요! 배달!', w / 2, 112); });
  COLA = make(90, 150, x => { rr(x, 5, 5, 80, 140, 14, '#b81712'); rr(x, 5, 5, 60, 140, 14, '#e8322a'); rr(x, 12, 0, 66, 14, 5, '#d9d9d9'); x.save(); x.translate(56, 128); x.rotate(-Math.PI / 2); x.fillStyle = '#fff'; x.font = '44px ' + FONT; x.fillText('콜라', 0, 4); x.restore(); });
  CONE = make(120, 140, x => { rr(x, 4, 118, 112, 20, 6, '#b8420c'); x.beginPath(); x.moveTo(50, 4); x.lineTo(70, 4); x.lineTo(102, 120); x.lineTo(18, 120); x.fillStyle = '#ff6a1f'; x.fill(); x.beginPath(); x.moveTo(38, 48); x.lineTo(82, 48); x.lineTo(91, 80); x.lineTo(29, 80); x.fillStyle = '#fff'; x.fill(); });
  TREE = make(260, 380, x => { x.fillStyle = '#6b3b20'; x.fillRect(118, 220, 24, 160); [[130, 120, 110], [70, 180, 66], [190, 176, 66]].forEach(a => oval(x, a[0], a[1], a[2], a[2] * .95, '#3d8a45')); oval(x, 100, 90, 66, 54, '#69b04f'); });
}
sprites();
if (document.fonts) Promise.all([document.fonts.load("40px 'Black Han Sans'", '배달노래방김밥치킨'), document.fonts.load("20px 'Do Hyeon'", '배달')]).then(sprites).catch(() => {});

const mixC = new Map();
function fog(hex, t) { // 멀수록 노을색으로
  t = Math.round(clamp(t, 0, 1) * 10); if (!t) return hex;
  const k = hex + t; let v = mixC.get(k);
  if (!v) { const n = parseInt(hex.slice(1), 16), f = [255, 205, 120], m = [n >> 16, n >> 8 & 255, n & 255].map((c, i) => Math.round(c + (f[i] - c) * t / 10)); mixC.set(k, v = `rgb(${m})`); }
  return v;
}

/* ---------- 상태 ---------- */
let mode = 'menu', segs, cars, P, bowls, bits, splats, floats, mirror, st, dest, shake = 0, tNow = 0, curveLeft = 0, curveT = 0, hillPh = 0, roadY = 0, sel = 1, nextCar, skyX = 0, choices;
const keys = new Set();
const bowl = () => ({ang: P ? P.a : 0, hop: 0, vh: 0, sq: 0});

function addSeg() {
  const i = segs.length, diff = st.done;
  if (curveLeft-- <= 0) { curveLeft = rnd(35, 90) | 0; curveT = i < 60 || Math.random() < .3 ? 0 : rnd(1.6, Math.min(6, 3.6 + diff * .4)) * pick([-1, 1]); }
  const prev = segs[i - 1], c = prev ? prev.c + (curveT - prev.c) * .07 : 0;
  hillPh += .035; roadY += Math.sin(hillPh) * 16 + Math.sin(hillPh * .37) * 9;
  const s = {i, c, y: roadY, props: [], x: 0, sy: 0, k: 0, clip: 0};
  if (i % 5 === 0) for (const side of [-1, 1]) {
    if (Math.random() < .86) s['b' + side] = {h: rnd(900, 2900), w: rnd(700, 1200), col: pick(['#e8926a', '#f0b27a', '#c96a55', '#e5c49a', '#a86a78', '#d98a8a']), sign: Math.random() < .75 ? Math.random() * 10 | 0 : -1};
    else s.props.push({t: 'tree', x: side * 1750});
  }
  if (i > 50) {
    const r = Math.random();
    if (i % 24 === 0) {
      if (r < .16) s.bump = 1;
      else if (r < .42) s.props.push({t: 'cone', x: pick(LANES) + rnd(-200, 200)});
      else if (r < .56) s.props.push({t: 'puddle', x: pick(LANES)});
      else if (r < .68) s.props.push({t: 'cola', x: pick(LANES)});
      else st.coinRun = {n: 6, x: pick(LANES)};
    }
    if (st.coinRun && st.coinRun.n && i % 3 === 0) { s.props.push({t: 'coin', x: st.coinRun.x}); st.coinRun.n--; }
  }
  segs.push(s);
}
function newRun(demo) {
  st = {t: 45, cash: 0, done: 0, tall: START_BOWLS, crash: 0, spilled: 0, mult: 1, inv: 0, dropT: 0, sneeze: rnd(9, 14), sneezing: 0, delivered: 0, coinRun: null, over: '', slip: 0, near: 0};
  P = {z: 0, x: 0, vx: 0, v: demo ? 2600 : 3000, a: 0, va: 0, boost: 1, on: false, lean: 0};
  segs = []; cars = []; bits = []; splats = []; floats = []; mirror = {cars: [], t: 0, chain: 0}; curveLeft = 0; curveT = 0; hillPh = 0; roadY = 0; nextCar = 12000;
  while (segs.length < DRAW + 20) addSeg();
  bowls = []; for (let i = 0; i < (demo ? 15 : START_BOWLS); i++) bowls.push(bowl());
  dest = {z: demo ? 1e12 : LEG, from: 0, name: pick(PLACES)};
}
const say = t => { const m = $('msg'); m.textContent = t; m.className = 'big'; void m.offsetWidth; m.className = 'big on'; };
const float = (t, c = '#ffd21f') => floats.push({t, c, l: 1.1, x: W / 2 + (P.x * .45) * U + rnd(-40, 40), y: PY - 430 * U});

/* ---------- 규칙 ---------- */
function drop(n, burst) {
  let k = 0;
  for (; k < n && bowls.length; k++) {
    const p = bowlPos(bowls.length - 1); bowls.pop();
    const dir = Math.sign(P.a) || pick([-1, 1]);
    bits.push({x: p.x, y: p.y, vx: dir * rnd(.15, .6) * H * (burst ? pick([-1, 1.3]) : 1), vy: -rnd(.2, burst ? 1 : .5) * H, r: 0, vr: rnd(-9, 9), s: 1, l: 2, k: 'bowl'});
    for (let j = 0; j < 5; j++) bits.push({x: p.x, y: p.y, vx: dir * rnd(-.1, .7) * H, vy: -rnd(.1, .8) * H, r: 0, vr: 0, s: rnd(.4, 1), l: 1, k: 'sauce'});
  }
  if (!k) return;
  st.spilled += k; sfx.clink(); setTimeout(sfx.clink, 60);
  mirror.t = .55; mirror.chain = Math.min(5, mirror.chain + k);
  if (burst && !calm || Math.random() < .3) splats.push({x: rnd(.15, .85) * W, y: rnd(.12, .45) * H, r: rnd(.06, .12) * H, l: 2.2, d: rnd(.6, 1.3)});
}
function jolt(f) { const m = f * (1 - lv('spring') * .13); bowls.forEach((b, i) => b.vh = Math.max(b.vh, m * (120 + 24 * i))); P.va += pick([-1, 1]) * m * .45; }
function crash(hit) {
  st.inv = 1.4; P.v *= .4; shake = 1; sfx.crash(); st.crash++;
  P.va += pick([-1, 1]) * .5; jolt(1.6); drop(Math.max(1, Math.round(1 + bowls.length * .16 - lv('spring') * .4)), true);
  say(pick(['으악!', '내 짜장면!', '보험 있으시죠?', '아이고 허리야!']));
  if (hit) { hit.fly = 1; hit.vy = 2600; hit.vx = (hit.x > P.x ? 1 : -1) * 1500; }
}
function deliver() {
  const n = bowls.length, pay = n * 500 * st.mult, clean = st.legSpill === st.spilled, bonus = clean ? 2000 : 0;
  st.cash += pay + bonus; st.done++; st.delivered += n; sfx.pay();
  const plus = Math.max(13, 23 - st.done); st.t += plus;
  mode = 'load'; sel = 1; keys.clear(); $('msg').className = 'big';
  $('ltitle').textContent = `${n}그릇 배달 완료! +${won(pay + bonus)}`;
  $('ltext').textContent = `${pick(THANKS)} 시간 +${plus}초${clean ? ', 안 쏟은 보너스 ' + won(bonus) : ''}. 다음 주문은 얼마나 실을까요?`;
  choices = [{n: 2, m: 1, t: '안전하게'}, {n: 5, m: 1.3, t: '욕심내서'}, {n: 9, m: 1.8, t: '미친 척'}];
  $('picks').innerHTML = choices.map((c, i) => `<button data-i="${i}"><span class="big">+${c.n}</span>${c.t}<br>수당 ×${c.m}<br>총 ${Math.min(MAX_BOWLS, n + c.n)}그릇</button>`).join('');
  mark(); show();
}
const mark = () => [...$('picks').children].forEach((b, i) => b.className = i === sel ? 'sel' : '');
function choose(i) {
  if (mode !== 'load') return;
  const c = choices[i]; st.mult = c.m;
  P.a = P.va = 0; bowls.forEach(b => { b.ang = 0; });
  for (let k = 0; k < c.n && bowls.length < MAX_BOWLS; k++) { const b = bowl(); b.hop = 260 + k * 90; bowls.push(b); }
  st.tall = Math.max(st.tall, bowls.length); st.legSpill = st.spilled; st.inv = 1.5; P.boost = 1;
  dest = {z: P.z + LEG * (1 + st.done * .05), from: P.z, name: pick(PLACES.filter(p => p !== dest.name))};
  mode = 'play'; keys.clear(); show(); say(['안전 배달 출발!', '욕심 배달 출발!', '이건 미친 짓이야!'][i]);
}
function finish(why) {
  mode = 'over'; keys.clear(); sfx.over(); st.endAt = performance.now();
  const best = st.cash > save.best; save.money += st.cash; save.best = Math.max(save.best, st.cash); save.runs++; store();
  const c = st.cash, rank = c < 3000 ? '첫날 잘린 알바' : c < 12000 ? '동네 배달 꿈나무' : c < 30000 ? '골목의 철가방' : c < 60000 ? '중력을 속이는 자' : '전설의 짜장 곡예사';
  $('otitle').textContent = why; $('otext').textContent = `오늘의 칭호: ${rank}`;
  $('total').textContent = won(c);
  $('stats').innerHTML = [['배달한 그릇', st.delivered + '개'], ['가장 높은 탑', st.tall + '층'], ['쏟은 그릇', st.spilled + '개'], ['뒤차 연쇄 사고', (st.pile || 0) + '대'], ['최고 기록', won(save.best) + (best && c ? ' (신기록!)' : '')]].map(a => `<span>${a[0]}</span><b>${a[1]}</b>`).join('');
  show();
}
function start() { audio(); newRun(); st.legSpill = 0; mode = 'play'; keys.clear(); show(); say('배달 시작!'); }
function toMenu() { mode = 'menu'; newRun(true); show(); }
function pause(on) { if (on && mode === 'play') mode = 'pause'; else if (!on && mode === 'pause') mode = 'play'; else return; keys.clear(); show(); }
function show() {
  $('menu').hidden = mode !== 'menu'; $('hud').hidden = mode === 'menu' || mode === 'over'; $('load').hidden = mode !== 'load'; $('pause').hidden = mode !== 'pause'; $('over').hidden = mode !== 'over';
  $('touch').hidden = !(touchy && mode === 'play');
  document.activeElement && document.activeElement.blur();
  if (mode === 'menu') shop();
}
function shop() {
  $('wallet').textContent = `지갑 ${won(save.money)}, 최고 기록 ${won(save.best)}`;
  $('shop').innerHTML = UPS.map(u => { const l = lv(u.id), c = COST[l]; return `<button data-u="${u.id}" ${c === undefined || c > save.money ? 'disabled' : ''}><b>${u.name} ${l}/5</b>${u.d}<br>${c === undefined ? '최고 단계' : won(c)}</button>`; }).join('');
}

/* ---------- 업데이트 ---------- */
function update(dt) {
  const demo = mode === 'menu', k = c => keys.has(c);
  tNow += dt;
  const steer = demo ? Math.sin(tNow * .7) * .25 : (k('ArrowRight') ? 1 : 0) - (k('ArrowLeft') ? 1 : 0);
  const ctrl = demo ? clamp(-P.a * 5 - P.va * 2, -1, 1) : (k('KeyD') ? 1 : 0) - (k('KeyA') ? 1 : 0);
  // 속도
  P.on = !demo && k('Space') && P.boost > 0 && !(P.dry);
  if (P.on) { P.boost -= dt / (1.8 + lv('boost') * .5); if (P.boost <= 0) P.dry = true; } else { P.boost = Math.min(1, P.boost + dt / 14); if (!k('Space')) P.dry = false; }
  const off = Math.abs(P.x) > ROAD;
  let tv = demo ? 3200 : P.on ? BOOST : k('ArrowDown') ? SLOW : k('ArrowUp') ? FAST : CRUISE; if (off) tv = Math.min(tv, 3400);
  P.v += (tv - P.v) * Math.min(1, dt * (tv < P.v ? 2.6 : P.on ? 2.4 : 1.3));
  const old = P.z; P.z += P.v * dt; const z = P.z + PZ;
  while (segs.length * SEG < P.z + (DRAW + 10) * SEG) addSeg();
  const seg = segs[z / SEG | 0], vf = P.v / CRUISE;
  // 운전
  st.slip = Math.max(0, st.slip - dt);
  const pvx = P.vx; P.vx += (steer * 1650 * clamp(vf, .5, 1.25) - P.vx) * Math.min(1, dt * (st.slip ? 1.2 : 8));
  P.x = clamp(P.x + (P.vx - seg.c * vf * vf * (demo ? 0 : 65)) * dt, -1700, 1700);
  if (demo) P.x *= 1 - dt * .4;
  P.lean += (P.vx / 1650 * .22 + seg.c * .015 - P.lean) * Math.min(1, dt * 9);
  if (off && !demo) { P.va += rnd(-1, 1) * dt * 5; if (Math.random() < dt * 7) jolt(.25); }
  // 탑: 뒤집힌 진자. 높을수록 스스로 서지 못함
  const n = bowls.length, unstable = clamp(-3.4 + (n - 5) * .34 - lv('neck') * .5, -4.5, 4.6);
  let acc = unstable * P.a - (P.vx - pvx) / dt * .00021 - seg.c * vf * vf * .15 + ctrl * 3 - P.va * 1.15;
  acc += Math.sin(tNow * 1.7) * Math.sin(tNow * .9) * .16;
  P.va += acc * dt; P.a += P.va * dt;
  if (Math.abs(P.a) > .75) { P.a = Math.sign(P.a) * .75; P.va *= .5; }
  let lead = P.a;
  for (const b of bowls) {
    b.ang += (lead - b.ang) * Math.min(1, dt * 55); lead = b.ang;
    if (b.hop > 0 || b.vh > 0) { b.vh -= 1500 * dt; b.hop += b.vh * dt; if (b.hop <= 0) { b.hop = 0; b.vh = 0; b.sq = 1; if (Math.random() < .25) sfx.clink(); } }
    b.sq = Math.max(0, b.sq - dt * 6);
  }
  if (demo) return;
  st.dropT -= dt;
  if (Math.abs(P.a) > FALL_AT && st.dropT <= 0 && n) { drop(1); st.dropT = .16; P.a *= .93; P.va *= .75; if (n > 1 && Math.random() < .3) say(pick(['쏟는다 쏟는다!', '안 돼!', '반대로! 반대로!'])); }
  // 재채기
  if (st.done >= 1) {
    st.sneeze -= dt;
    if (st.sneeze < 1.3 && !st.sneezing) { st.sneezing = 1; say('에… 에…'); }
    if (st.sneeze <= 0) { st.sneeze = rnd(13, 22); st.sneezing = 0; sfx.sneeze(); say('에취!!'); P.va += pick([-1, 1]) * .6; jolt(.9); shake = .4; }
  }
  // 도로 위 물건
  st.inv = Math.max(0, st.inv - dt);
  for (let i = (old + PZ) / SEG | 0; i < (z / SEG | 0); i++) {
    const s = segs[i + 1];
    if (s.bump) { sfx.bump(); jolt(clamp((P.v - 2600) / 4200, .1, 1.7)); if (P.v > 5000) float('덜컹!', '#fff'); }
    for (const p of s.props) {
      const d = Math.abs(p.x - P.x);
      if (p.got) continue;
      if (p.t === 'coin' && d < 230 + lv('magnet') * 230) { p.got = 1; st.cash += 100; sfx.coin(); const f = floats.find(f => f.sum && f.l > .3); if (f) { f.sum += 100; f.t = '+' + f.sum; f.l = 1.1; } else { float('+100'); floats[floats.length - 1].sum = 100; } }
      if (p.t === 'cola' && d < 260 + lv('magnet') * 120) { p.got = 1; P.boost = 1; P.dry = false; sfx.pay(); float('부스터 충전!', '#fff'); }
      if (p.t === 'puddle' && d < 330 && !st.slip) { st.slip = 1.1; P.va += Math.sign(P.vx || rnd(-1, 1)) * -.25; float('미끌!', '#bfe9ff'); }
      if (p.t === 'cone' && d < 190 && !st.inv) { p.got = 1; sfx.bump(); jolt(.9); P.v *= .75; shake = .3; float('툭!', '#fff'); bits.push({x: W / 2, y: PY, vx: rnd(-.6, .6) * H, vy: -H * .9, r: 0, vr: 9, s: 1, l: 1.5, k: 'cone'}); }
    }
  }
  // 다른 차
  if (P.z > nextCar) {
    const lane = Math.random() * 3 | 0, front = P.z + DRAW * SEG * .95;
    if (front < dest.z - 4000 && !cars.some(c => c.lane === lane && c.z > front - 3000)) cars.push({z: front, lane, x: LANES[lane] + rnd(-90, 90), v: LANE_V[lane], k: Math.random() * CARS.length | 0, h: 0});
    nextCar = P.z + rnd(3600, 7600) * Math.max(.5, 1 - st.done * .07);
  }
  for (const c of cars) {
    const before = c.pz === undefined ? c.z - old - PZ : c.pz;
    if (c.fly) { c.h += c.vy * dt; c.vy -= 3000 * dt; c.x += c.vx * dt; c.r = (c.r || 0) + dt * 9; c.z += (P.v + 2500) * dt; continue; }
    c.z += c.v * dt; const rel = c.pz = c.z - z, d = Math.abs(c.x - P.x), w = CARS[c.k].w / 2 + 75;
    if (before > 0 && rel <= 120 && !c.done) {
      c.done = 1;
      if (d < w) { if (!st.inv) crash(c); }
      else if (d < w + 210 && P.v > 5000) { st.cash += 300; sfx.honk(); float('아슬아슬 +300', '#fff'); }
    }
  }
  cars = cars.filter(c => c.z > P.z + 60 && c.h > -3000);
  // 백미러 연쇄 사고 (블랙박스 영상이 떡상)
  if (mirror.t > 0 && (mirror.t -= dt) <= 0) {
    const n = mirror.chain; mirror.chain = 0; mirror.show = 2.4; mirror.cars = Array.from({length: n}, (_, i) => ({k: Math.random() * CARS.length | 0, t: -i * .22, d: pick([-1, 1]), hit: 0}));
  }
  if (mirror.show > 0) { mirror.show -= dt; for (const m of mirror.cars) { m.t += dt; if (m.t > .35 && !m.hit) { m.hit = 1; noise(.2, .3, 700); st.pile = (st.pile || 0) + 1; st.cash += 200; } } if (mirror.show <= 0 && mirror.cars.length > 1) float(`${mirror.cars.length}중 추돌 영상 떡상 +${mirror.cars.length * 200}`); }
  st.t -= dt;
  if (!bowls.length) finish('그릇 전멸!');
  else if (z >= dest.z) deliver();
  else if (st.t <= 0) { st.t = 0; finish('면이 다 불었습니다'); }
}
function fx(dt) {
  shake = Math.max(0, shake - dt * 2.2);
  for (const b of bits) { b.l -= dt; b.vy += H * 2.1 * dt; b.x += b.vx * dt; b.y += b.vy * dt; b.r += b.vr * dt; if (b.k !== 'sauce') b.s += dt * 1.3; }
  bits = bits.filter(b => b.l > 0 && b.y < H * 1.3);
  for (const s of splats) { s.l -= dt; s.y += H * .03 * dt; } splats = splats.filter(s => s.l > 0);
  for (const f of floats) { f.l -= dt; f.y -= H * .12 * dt; } floats = floats.filter(f => f.l > 0);
}

/* ---------- 그리기 ---------- */
const quad = (a, b, c, d, e, f, h, i, col) => { g.fillStyle = col; g.beginPath(); g.moveTo(a, b); g.lineTo(c, d); g.lineTo(e, f); g.lineTo(h, i); g.fill(); };
function sky() {
  const q = g.createLinearGradient(0, 0, 0, HZ + 60); q.addColorStop(0, '#ff9a2e'); q.addColorStop(.6, '#ffc04a'); q.addColorStop(1, '#ffe39a'); g.fillStyle = q; g.fillRect(0, 0, W, H);
  oval(g, W * .68 - skyX * .3, HZ * .62, H * .11, H * .11, '#fff1bd');
  for (const [par, col, hh, bw, seed] of [[.5, '#f5a95a', .17, .085, 3], [1, '#dd8250', .11, .06, 7]]) {
    const w = H * bw, o = skyX * par; g.fillStyle = col;
    for (let i = Math.floor((o - 60) / w); i * w - o < W + w; i++) { const r = Math.abs(Math.sin(i * 12.9898 + seed) * 43758.5) % 1, bh = H * hh * (.35 + r); g.fillRect(i * w - o, HZ - bh, w + 1, bh + 60); if (r > .75) g.fillRect(i * w - o + w * .45, HZ - bh - H * .03, 3, H * .03); }
  }
}
function world() {
  const base = P.z / SEG | 0, frac = P.z / SEG - base, ps = segs[(P.z + PZ) / SEG | 0], ps2 = segs[ps.i + 1], pf = (P.z + PZ) / SEG - ps.i;
  const camY = ps.y + (ps2.y - ps.y) * pf + CAMH, camX = P.x * .55;
  skyX += ps.c * P.v * .000006 * H * .12;
  let x = -ps.c * 10, dx = -ps.c * frac;
  for (let i = 0; i <= DRAW; i++) { const s = segs[base + i], cz = Math.max(60, s.i * SEG - P.z), k = S / cz; s.k = k; s.x = W / 2 + (x - camX) * k; s.sy = Math.round(HZ - (s.y - camY) * k); x += dx; dx += s.c; }
  // 도로: 앞에서 뒤로, 언덕에 가린 부분은 건너뜀
  let top = H + 200; g.fillStyle = '#e8b77a'; g.fillRect(0, HZ, W, H - HZ);
  for (let i = 0; i < DRAW; i++) {
    const a = segs[base + i], b = segs[base + i + 1], t = (i / DRAW) ** 2 * .95, alt = (a.i >> 2) % 2; b.clip = top;
    if (b.sy >= top || b.sy >= a.sy) continue;
    const y1 = Math.min(a.sy, top), y2 = b.sy; top = b.sy;
    const f = clamp((y1 - b.sy) / (a.sy - b.sy), 0, 1), ax = b.x + (a.x - b.x) * f, ak = b.k + (a.k - b.k) * f;
    g.fillStyle = fog(alt ? '#dfa873' : '#e8b883', t); g.fillRect(0, y2, W, y1 - y2);
    const band = (l, r, c) => quad(b.x + l * b.k, y2, b.x + r * b.k, y2, ax + r * ak, y1, ax + l * ak, y1, fog(c, t));
    band(-1420, 1420, alt ? '#d4231c' : '#fff6dc'); band(-ROAD, ROAD, a.bump ? '#ffd21f' : alt ? '#6d5450' : '#735a55');
    if (a.bump) for (let q = -6; q < 6; q += 2) band(q * 216, q * 216 + 216, '#2a1510');
    else if (alt && t < .8) { band(-445, -405, '#ffe9b8'); band(405, 445, '#ffe9b8'); }
  }
  // 물건: 뒤에서 앞으로
  const bySeg = new Map(); for (const c of cars) { const i = c.z / SEG | 0; if (!bySeg.has(i)) bySeg.set(i, []); bySeg.get(i).push(c); }
  const warn = [];
  for (let i = DRAW - 6; i > 1; i--) {
    const s = segs[base + i], t = (i / DRAW) ** 2 * .95, cz = s.i * SEG - P.z, near = clamp((cz - 100) / 500, 0, 1);
    const cl = s.clip && s.sy > s.clip; if (cl) { g.save(); g.beginPath(); g.rect(0, 0, W, s.clip); g.clip(); }
    for (const side of [-1, 1]) {
      const b = s['b' + side]; if (!b) continue;
      const e = segs[base + Math.min(DRAW, i + 4)], nx = s.x + side * 1900 * s.k, ex = e.x + side * 1900 * e.k, hh = b.h * s.k, eh = b.h * e.k;
      if (side < 0 ? nx < -W * .5 && ex < 0 : nx > W * 1.5 && ex > W) continue;
      quad(nx, s.sy, ex, e.sy, ex, e.sy - eh, nx, s.sy - hh, fog(b.col, t));
      if (i < 70) for (let r = 0; r < b.h / 420 - .7; r++) for (let q = 0; q < 3; q++) { // 창문
        const a1 = .1 + q * .3, a2 = a1 + .18, h1 = (r * 420 + 260) / b.h, h2 = h1 + 210 / b.h, L = (u, v) => [nx + (ex - nx) * u, s.sy + (e.sy - s.sy) * u - (hh + (eh - hh) * u) * v];
        if (h2 < .98) quad(...L(a1, h1), ...L(a2, h1), ...L(a2, h2), ...L(a1, h2), fog((r * 3 + q + s.i) % 4 ? '#8a4a4a' : '#fff0b0', t));
      }
      const fw = b.w * s.k; g.fillStyle = fog('#9c5148', t); g.fillRect(side < 0 ? nx - fw : nx, s.sy - hh, fw, hh);
      if (b.sign >= 0) { const im = SIGNS[b.sign], w = 260 * s.k, h = w * im.height / im.width; g.globalAlpha = near * (1 - t * .6); g.drawImage(im, side < 0 ? nx : nx - w, s.sy - Math.min(hh * .95, 1500 * s.k), w, h); g.globalAlpha = 1; }
    }
    const spr = (im, wx, w, lift = 0) => { const pw = w * s.k, ph = pw * im.height / im.width; g.drawImage(im, s.x + wx * s.k - pw / 2, s.sy - ph - lift * s.k, pw, ph); };
    for (const p of s.props) {
      if (p.got) continue;
      if (p.t === 'tree') { g.globalAlpha = near; spr(TREE, p.x, 620); g.globalAlpha = 1; }
      else if (p.t === 'cone') spr(CONE, p.x, 190);
      else if (p.t === 'cola') spr(COLA, p.x, 150, 90 + Math.sin(tNow * 5) * 30);
      else if (p.t === 'puddle') { oval(g, s.x + p.x * s.k, s.sy, 330 * s.k, 60 * s.k, '#7fc4dd'); oval(g, s.x + (p.x - 60) * s.k, s.sy - 8 * s.k, 170 * s.k, 22 * s.k, '#c9ecf5'); }
      else { const w = Math.abs(Math.cos(tNow * 4 + s.i)) * 70 + 12, cx = s.x + p.x * s.k, cy = s.sy - 150 * s.k; oval(g, cx + 8 * s.k, cy, w * s.k, 78 * s.k, '#b98a00'); oval(g, cx, cy, w * s.k, 78 * s.k, '#ffd21f'); oval(g, cx, cy, w * .6 * s.k, 50 * s.k, '#fff0a0'); }
      if (p.t === 'cone' && Math.abs(p.x - P.x) < 230 && cz < 7000 && cz > PZ) warn.push([s.x + p.x * s.k, s.sy - 260 * s.k]);
    }
    if (mode !== 'menu' && (dest.z / SEG | 0) === s.i) { // 도착 아치
      g.fillStyle = '#8e120f'; for (const q of [-1450, 1390]) g.fillRect(s.x + q * s.k, s.sy - 1500 * s.k, 60 * s.k, 1500 * s.k);
      const w = 2900 * s.k; g.drawImage(ARCH, s.x - w / 2, s.sy - 1650 * s.k, w, w / 6);
    }
    if (cl) g.restore();
    for (const c of bySeg.get(s.i) || []) {
      const e = segs[s.i + 1], f = c.z / SEG - s.i, k = 1 / (1 / s.k + (1 / e.k - 1 / s.k) * f), cx = s.x + (e.x - s.x) * f + c.x * k, cy = HZ - (s.y + (e.y - s.y) * f - camY) * k, q = CARS[c.k], w = q.w * k, h = w * q.c.height / q.c.width;
      if (s.clip && cy - h > s.clip) continue;
      if (c.z - P.z < PZ * .75 && !c.fly) g.globalAlpha = .35;
      g.save(); if (s.clip && cy > s.clip + 2 && !c.fly) { g.beginPath(); g.rect(0, 0, W, s.clip); g.clip(); }
      g.translate(cx, cy - c.h * k - h / 2); if (c.r) g.rotate(c.r); g.drawImage(q.c, -w / 2, -h / 2, w, h); g.restore(); g.globalAlpha = 1;
      const rel = c.z - P.z - PZ; if (!c.fly && rel > 0 && rel < (P.v - c.v) * 2.2 && Math.abs(c.x - P.x) < q.w / 2 + 120) warn.push([cx, cy - h - 8]);
    }
  }
  return warn;
}
let px0 = 0;
function headPos() { const x = px0, r = P.lean, h = 560 * U; return [x + Math.sin(r) * h, PY - Math.cos(r) * h]; }
function bowlPos(i) {
  let [x, y] = headPos(); const u = clamp(U * 46 * Math.min(1, 21 / bowls.length), 4, 60); y -= 12 * U;
  for (let j = 0; j < i; j++) { const a = bowls[j].ang * (.35 + .9 * j / bowls.length) * 1.1; x += Math.sin(a) * u; y -= Math.cos(a) * u; }
  const b = bowls[i]; return {x: x + 0, y: y - (b ? b.hop * U : 0), u};
}
function rider() {
  const u = U; px0 = W / 2 + P.x * .45 * u;
  oval(g, px0, PY + 4 * u, 150 * u, 22 * u, '#2a151066');
  if (st.inv > 0 && mode === 'play' && (st.inv * 12 | 0) % 2) g.globalAlpha = .6;
  g.save(); g.translate(px0, PY); g.rotate(P.lean); g.scale(u, u);
  if (P.on) for (const s of [-1, 1]) { const l = rnd(90, 190); g.beginPath(); g.moveTo(s * 80 - 26, -100); g.quadraticCurveTo(s * 80 + rnd(-20, 20), l, s * 80, l); g.quadraticCurveTo(s * 80 + 30, 0, s * 80 + 26, -100); g.fillStyle = '#ff6a2b'; g.fill(); oval(g, s * 80, -60, 15, 50, '#fff0a0'); }
  rr(g, -26, -120, 52, 120, 22, '#1d1512'); rr(g, -9, -112, 18, 108, 9, '#55433d');           // 바퀴
  if (lv('boost') || P.on) for (const s of [-80, 80]) { rr(g, s - 25, -200, 50, 110, 16, '#8d8d92'); rr(g, s - 25, -200, 20, 110, 12, '#c9c9ce'); }
  rr(g, -78, -230, 156, 130, 34, '#b01b15'); rr(g, -78, -230, 128, 130, 34, '#e02a21');        // 스쿠터
  rr(g, -36, -176, 72, 26, 10, '#ffd21f'); rr(g, -34, -138, 68, 28, 4, '#fff'); g.fillStyle = '#2a1510'; g.font = '15px ' + FONT; g.textAlign = 'center'; g.fillText('배달 1004', 0, -118);
  rr(g, -150, -300, 60, 18, 9, '#3a2a25'); rr(g, 90, -300, 60, 18, 9, '#3a2a25');
  oval(g, -160, -345, 24, 17, '#c9dbe0'); oval(g, 160, -345, 24, 17, '#c9dbe0');
  rr(g, -92, -262, 60, 90, 28, '#28405e'); rr(g, 32, -262, 60, 90, 28, '#1d3048');             // 다리
  g.lineCap = 'round'; g.lineWidth = 42; g.strokeStyle = '#ffd21f'; g.beginPath(); g.moveTo(-58, -400); g.quadraticCurveTo(-130, -390, -122, -305); g.stroke(); g.strokeStyle = '#d9a90a'; g.beginPath(); g.moveTo(58, -400); g.quadraticCurveTo(130, -390, 122, -305); g.stroke();
  rr(g, -74, -430, 148, 200, 44, '#e0b010'); rr(g, -74, -430, 120, 200, 44, '#ffd21f');
  g.fillStyle = '#d4231c'; g.font = '46px ' + FONT; g.fillText('만리', 0, -345); g.fillText('장성', 0, -296);
  oval(g, 0, -488, 72, 70, '#b01b15'); oval(g, -8, -492, 62, 62, '#e02a21'); g.fillStyle = '#fff'; g.fillRect(-10, -557, 22, 112); oval(g, -34, -520, 13, 20, '#ff8a80');
  rr(g, -118, -574, 236, 16, 8, '#7d868a'); rr(g, -118, -576, 236, 8, 4, '#dfe6e8');           // 쟁반
  g.restore();
  for (let i = 0; i < bowls.length; i++) {
    const p = bowlPos(i), b = bowls[i], a = b.ang * (.35 + .9 * i / bowls.length) * 1.1, w = p.u * 4.6, h = w * 110 / 260;
    g.save(); g.translate(p.x, p.y); g.rotate(a); g.scale(1 + b.sq * .12, 1 - b.sq * .16); g.drawImage(BOWL, -w / 2, -h, w, h); g.restore();
  }
  g.globalAlpha = 1;
  if (bowls.length && Math.abs(P.a) > .3 && mode === 'play') { // 위험 표시: 눌러야 할 키
    const p = bowlPos(bowls.length - 1), s = P.a > 0 ? -1 : 1, r = H * .035, x = clamp(p.x + s * H * .12, r + 8, W - r - 8);
    oval(g, x, p.y, r, r, '#d4231c'); g.fillStyle = '#fff'; g.font = `${r * 1.25}px ${FONT}`; g.textAlign = 'center'; g.fillText(s < 0 ? 'A' : 'D', x, p.y + r * .43);
  }
}
function overlay(warn) {
  for (const [x, y] of warn) { const r = Math.max(15, H * .026), yy = Math.max(y - r, HZ * .55); g.beginPath(); g.moveTo(x, yy + r * 1.7); g.lineTo(x - r * .6, yy + r * .6); g.lineTo(x + r * .6, yy + r * .6); g.fillStyle = '#d4231c'; g.fill(); oval(g, x, yy, r, r, '#d4231c'); g.fillStyle = '#fff'; g.font = `${r * 1.5}px ${FONT}`; g.textAlign = 'center'; g.fillText('!', x, yy + r * .55); }
  for (const b of bits) {
    g.save(); g.translate(b.x, b.y); g.rotate(b.r); const w = 210 * U * b.s;
    if (b.k === 'sauce') oval(g, 0, 0, 17 * U * b.s, 13 * U * b.s, '#3b1a0e'); else { const im = b.k === 'cone' ? CONE : BOWL; g.drawImage(im, -w / 2, -w / 4, w, w * im.height / im.width); }
    g.restore();
  }
  for (const s of splats) { // 카메라에 튄 짜장
    g.globalAlpha = Math.min(.92, s.l); g.fillStyle = '#3b1a0e'; g.beginPath(); for (let i = 0; i < 40; i++) { const a = i / 40 * Math.PI * 2, r = s.r * (.72 + .28 * Math.sin(a * 5 + s.d * 9) * Math.sin(a * 3 + s.d)); g.lineTo(s.x + Math.cos(a) * r, s.y + Math.sin(a) * r); } g.fill();
    for (const q of [-.4, .15, .5]) { const w = s.r * .16, l = s.r * (1 + (2.2 - s.l) * s.d * (.6 + q)); g.beginPath(); g.roundRect(s.x + q * s.r - w / 2, s.y, w, l, w / 2); g.fill(); }
    oval(g, s.x - s.r * .3, s.y - s.r * .3, s.r * .2, s.r * .1, '#7a4024'); g.globalAlpha = 1;
  }
  if (mirror.show > 0 && mode !== 'menu') {
    const w = Math.min(320, W * .4), h = w * .42, x = W / 2 - w / 2, y = 12; rr(g, x - 6, y - 6, w + 12, h + 12, 18, '#2a1510');
    g.save(); g.beginPath(); g.roundRect(x, y, w, h, 13); g.clip(); g.fillStyle = '#ffd98a'; g.fillRect(x, y, w, h); quad(x + w * .42, y + h * .35, x + w * .58, y + h * .35, x + w * 1.1, y + h, x - w * .1, y + h, '#735a55');
    oval(g, x + w / 2, y + h * .82, w * .3, h * .1, '#3b1a0e');
    mirror.cars.forEach((m, i) => { if (m.t < -.1) return; const q = CARS[m.k].c, t = clamp((m.t + .1) / .45, 0, 1), cw = w * (.08 + .2 * t), ch = cw * q.height / q.width; g.save(); g.translate(x + w * (.5 + (i - (mirror.cars.length - 1) / 2) * .17 * t), y + h * (.42 + .34 * t)); if (m.hit) g.rotate(m.d * Math.min(2.6, (m.t - .35) * 8)); g.drawImage(q, -cw / 2, -ch / 2, cw, ch); g.restore(); });
    g.restore();
  }
  g.textAlign = 'center'; g.lineJoin = 'round';
  for (const f of floats) { g.globalAlpha = Math.min(1, f.l * 2); g.font = `${clamp(H * .035, 20, 34)}px ${FONT}`; g.lineWidth = 7; g.strokeStyle = '#2a1510'; g.strokeText(f.t, f.x, f.y); g.fillStyle = f.c; g.fillText(f.t, f.x, f.y); } g.globalAlpha = 1;
  if (P.on && !calm) { g.strokeStyle = '#ffffff90'; g.lineWidth = 3; for (let i = 0; i < 16; i++) { const a = rnd(0, 7), r = rnd(.5, .8) * W; g.beginPath(); g.moveTo(W / 2 + Math.cos(a) * r, HZ + Math.sin(a) * r); g.lineTo(W / 2 + Math.cos(a) * r * 1.25, HZ + Math.sin(a) * r * 1.25); g.stroke(); } }
}
function draw() {
  g.save(); if (shake && !calm) g.translate(rnd(-1, 1) * shake * 14, rnd(-1, 1) * shake * 14);
  if (mode === 'menu' && W > 820) g.translate(W * .2, 0); // 메뉴 카드 옆에 주인공을 둠
  if (mode === 'menu' && W > 820) { const w = W; g.save(); g.translate(-w * .2, 0); sky(); g.fillStyle = '#e8b77a'; g.fillRect(0, HZ, w, H); g.restore(); } else sky();
  const warn = world(); rider(); overlay(warn); g.restore();
}
const HINTS = [[0, '<kbd>←</kbd> <kbd>→</kbd> 로 차를 피하세요', '◀ ▶ 버튼으로 차를 피하세요'], [5, '탑이 기울면 <kbd>A</kbd> <kbd>D</kbd> 로 반대쪽을 누르세요', '탑이 기울면 균형 버튼으로 반대쪽을 누르세요'], [11, '<kbd>스페이스</kbd> 부스터! 대신 커브에서 위험해요', '부스터는 빠르지만 커브에서 위험해요'], [16, '', '']];
let hintNow = '';
const text = (el, t) => { if (el.textContent !== t) el.textContent = t; };
function hud() {
  if (mode === 'menu') return;
  text($('time'), String(Math.ceil(st.t))); $('time').classList.toggle('low', st.t < 8);
  text($('money'), won(st.cash)); text($('bowls'), `짜장 ${bowls.length}그릇, 수당 ×${st.mult}`);
  text($('dest'), `${dest.name}까지 ${Math.max(0, (dest.z - P.z - PZ) / 100 | 0)}m`);
  $('dist').firstChild.style.width = clamp((P.z - dest.from) / (dest.z - dest.from) * 100, 0, 100) + '%'; $('boost').firstChild.style.width = clamp(P.boost * 100, 0, 100) + '%';
  let h = ''; if (!st.done && save.runs < 2) for (const [t, s, u] of HINTS) if (45 - st.t >= t) h = touchy ? u : s;
  if (h !== hintNow) { hintNow = h; $('hint').innerHTML = h; $('hint').hidden = !h; $('hint').style.bottom = touchy ? '180px' : ''; }
}

/* ---------- 입력: 한글 자판 상태에서도 되도록 e.code 사용 ---------- */
let touchy = matchMedia('(pointer: coarse)').matches;
const GAME = ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Space', 'KeyA', 'KeyD'];
addEventListener('keydown', e => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  const c = e.code; if (GAME.includes(c)) e.preventDefault();
  if (touchy) { touchy = false; $('touch').hidden = true; } // 키보드를 쓰면 화면 버튼 숨김
  if (mode === 'play') keys.add(c);
  if (e.repeat) return;
  audio();
  if (c === 'KeyM') { save.mute = !save.mute; if (master) master.gain.value = save.mute ? 0 : .5; store(); }
  if (c === 'KeyP' || c === 'Escape') return pause(mode === 'play');
  const ok = c === 'Space' || c === 'Enter';
  if (ok) e.preventDefault();
  if (mode === 'menu' && ok) { const a = document.activeElement; a && a.dataset.u ? a.click() : start(); }
  else if (mode === 'pause' && ok) pause(false);
  else if (mode === 'over' && ok && performance.now() - st.endAt > 700) start();
  else if (mode === 'load') {
    if (/^(Digit|Numpad)[123]$/.test(c)) choose(+c.slice(-1) - 1);
    else if (c === 'ArrowLeft' || c === 'ArrowRight') { sel = clamp(sel + (c === 'ArrowLeft' ? -1 : 1), 0, 2); mark(); }
    else if (ok) choose(sel);
  }
});
addEventListener('keyup', e => { keys.delete(e.code); if (e.key === 'Meta') keys.clear(); });
addEventListener('blur', () => pause(true));
document.addEventListener('visibilitychange', () => { if (document.hidden) pause(true); });
addEventListener('pointerdown', e => { audio(); if (e.pointerType === 'touch' && !touchy) { touchy = true; $('touch').hidden = mode !== 'play'; } });
addEventListener('contextmenu', e => e.preventDefault());
for (const b of document.querySelectorAll('#touch button')) {
  b.addEventListener('pointerdown', e => { e.preventDefault(); b.setPointerCapture(e.pointerId); keys.add(b.dataset.k); b.classList.add('on'); });
  for (const t of ['pointerup', 'pointercancel', 'lostpointercapture']) b.addEventListener(t, () => { keys.delete(b.dataset.k); b.classList.remove('on'); });
}
$('start').onclick = $('again').onclick = start; $('resume').onclick = () => pause(false); $('pbtn').onclick = () => pause(true);
$('quit').onclick = () => finish('자체 퇴근'); $('tomenu').onclick = toMenu;
$('picks').onclick = e => { const b = e.target.closest('button'); if (b) choose(+b.dataset.i); };
$('shop').onclick = e => { const b = e.target.closest('button'); if (!b || b.disabled) return; const u = b.dataset.u, c = COST[lv(u)]; if (c <= save.money) { save.money -= c; save.up[u] = lv(u) + 1; store(); sfx.pay(); shop(); } };

/* ---------- 루프 ---------- */
let last = performance.now();
function frame(now) {
  requestAnimationFrame(frame);
  let dt = Math.min(.05, (now - last) / 1000); last = now;
  if (mode === 'play' || mode === 'menu') for (let n = Math.max(1, Math.ceil(dt / .017)), i = 0; i < n && (mode === 'play' || mode === 'menu'); i++) if (dt > 0) update(dt / n);
  if (mode !== 'pause') fx(dt);
  if (engG) { engG.gain.setTargetAtTime(mode === 'play' ? .07 : 0, ac.currentTime, .05); eng.frequency.setTargetAtTime(45 + P.v * .011, ac.currentTime, .05); }
  music(); draw(); hud();
}
toMenu(); requestAnimationFrame(frame);
// 자동 테스트용
window.__game = {get s() { return {mode, st, P, n: bowls.length, cars, segs, dest}; }, keys, update, start, choose, save};
}
