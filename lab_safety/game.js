{
const $ = id => document.getElementById(id);
const rand = (a, b) => a + Math.random() * (b - a);
const pick = a => a[Math.floor(Math.random() * a.length)];
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const shuffle = a => { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;

/* ───────── 안전수칙 데이터: 위험을 추가하려면 여기에 넣고 POSES에 자세를, PROPS에 소품을 더하면 된다.
   sink=세척대로 데려감, aisle=학생이 통로에 나옴, fire=사고 때 불, lit=램프 켜짐 ───────── */
const HAZARDS = {
  goggles: { g: '몸가짐', ttl: 18, say: ['아 답답해', '김 서려서 안 보여'], see: '보안경을 이마에 올린 채 실험하고 있다.',
    right: '보안경을 다시 쓰게 한다',
    wrong: [['실눈을 뜨고 하라고 한다', '실눈 떠도 튀는 약품은 못 막는다'], ['금방 끝나니 그냥 둔다', '사고도 금방 난다'], ['한 걸음 떨어져서 하게 한다', '한 걸음쯤은 약품도 튄다']],
    rule: '실험이 끝날 때까지 보안경을 벗지 않는다.', why: '약품이나 유리 조각이 눈에 튈 수 있다.', accident: '눈에 약품이 튀었다' },
  tube: { g: '불과 열', ttl: 14, say: ['야 이거 봐 봐', '끓는다 끓는다'], see: '끓는 시험관 입구가 옆 친구를 향하고 있다.',
    right: '사람이 없는 쪽으로 돌린다',
    wrong: [['입구를 손가락으로 막는다', '막으면 압력이 차서 더 위험하다'], ['입구를 들여다본다', '얼굴에 튄다'], ['불을 키워 빨리 끝낸다', '세게 끓으면 확 튀어나온다']],
    rule: '가열하는 시험관 입구는 사람이 없는 쪽으로 둔다.', why: '갑자기 끓어오르면 뜨거운 액체가 입구로 튀어나온다.', accident: '끓던 액체가 튀었다' },
  lamp: { g: '불과 열', fire: 1, lit: 1, cap: 1, ttl: 12, say: ['후우우', '왜 안 꺼지지'], see: '알코올램프를 입으로 불어 끄려고 한다.',
    right: '옆에서 뚜껑을 덮어 끈다',
    wrong: [['한 번에 세게 불게 한다', '불꽃이 번지거나 램프 안으로 들어갈 수 있다'], ['램프를 흔들어 끈다', '알코올이 쏟아지면 불바다가 된다'], ['다 탈 때까지 둔다', '켜 둔 불은 언제든 옮겨붙는다']],
    rule: '알코올램프는 입으로 불지 않고 뚜껑을 덮어 끈다.', why: '불꽃이 번지거나 램프 안의 알코올에 불이 붙을 수 있다.', accident: '책상에 불이 붙었다' },
  chem: { g: '다쳤을 때', sink: 1, ttl: 11, say: ['앗 따가', '손에 묻었어!'], see: '손에 약품이 튀었다.',
    right: '세척대로 데려가 물로 씻긴다',
    wrong: [['휴지로 닦고 계속한다', '닦기만 하면 피부에 약품이 남는다'], ['다른 약품으로 중화한다', '중화할 때 나는 열에 또 다친다'], ['장갑을 끼워 준다', '약품이 장갑 안에 갇힌다']],
    rule: '피부에 약품이 묻으면 바로 흐르는 물에 충분히 씻는다.', why: '오래 닿아 있을수록 많이 다친다. 씻고 나서 선생님께 알린다.', accident: '손의 상처가 심해졌다' },
  glass: { g: '유리와 도구', aisle: 1, sweep: 1, ttl: 16, say: ['헐 깨졌다', '내가 주울게'], see: '깨진 유리를 맨손으로 줍고 있다.',
    right: '물러서게 하고 빗자루로 쓴다',
    wrong: [['큰 조각부터 손으로 줍는다', '큰 조각이 더 깊게 벤다'], ['발로 책상 밑에 민다', '다음 사람이 밟는다'], ['일반 쓰레기통에 버린다', '치우는 분이 다친다. 따로 모아야 한다']],
    rule: '깨진 유리는 맨손으로 만지지 않고 빗자루와 쓰레받기로 치운다.', why: '작은 조각에도 깊이 베인다. 모은 유리는 따로 버린다.', accident: '유리에 손을 베였다' },
  hair: { g: '몸가짐', lit: 1, fire: 1, ttl: 14, say: ['앞머리 거슬려', '머리끈 없는데'], see: '긴 머리를 풀고 불 앞에서 실험하고 있다.',
    right: '머리를 뒤로 묶게 한다',
    wrong: [['머리를 귀 뒤로 넘기게 한다', '고개를 숙이면 다시 흘러내린다'], ['불을 조금 줄이게 한다', '작은 불에도 머리카락은 바로 탄다'], ['고개를 들고 하라고 한다', '실험하다 보면 또 숙이게 된다']],
    rule: '긴 머리는 뒤로 묶고 실험한다.', why: '머리카락이 불이나 약품에 닿기 쉽다.', accident: '머리카락 끝이 탔다' },
  food: { g: '몸가짐', ttl: 18, say: ['너도 먹을래?', '배고파'], see: '실험대에서 과자를 먹고 있다.',
    right: '치우고 나가서 손 씻고 먹게 한다',
    wrong: [['약품 없는 쪽에서 먹게 한다', '실험대 어디에 약품이 묻었는지 모른다'], ['얼른 다 먹게 한다', '빨리 먹어도 약품은 같이 들어간다'], ['젓가락으로 먹게 한다', '손만 문제가 아니라 과자에도 묻는다']],
    rule: '과학실에서는 음식을 먹거나 마시지 않는다.', why: '손이나 실험대에 묻은 약품이 입으로 들어갈 수 있다.', accident: '과자에 약품이 묻어 배탈이 났다' },
  run: { g: '몸가짐', aisle: 1, ttl: 13, say: ['나 잡아 봐', '비켜 비켜'], see: '실험대 사이를 뛰어다니고 있다.',
    right: '멈춰 세우고 자리로 걸어가게 한다',
    wrong: [['넓은 쪽에서 뛰게 한다', '과학실에 뛰어도 되는 곳은 없다'], ['빈손이니 그냥 둔다', '빈손이어도 남의 약품을 친다'], ['쫓아가서 잡는다', '같이 뛰면 둘 다 부딪힌다']],
    rule: '과학실에서는 뛰거나 장난치지 않는다.', why: '부딪히면 약품이 쏟아지고 유리가 깨진다.', accident: '실험대에 부딪혀 비커를 엎었다' },
  bag: { g: '몸가짐', ttl: 18, say: ['가방 둘 데가 없네', '거기 내 가방'], see: '통로 한가운데에 가방을 던져 놓았다.',
    right: '가방을 통로 밖에 치우게 한다',
    wrong: [['밟지 말라고 말해 준다', '약품을 들면 발밑이 안 보인다'], ['실험대 위에 올린다', '실험대 위에는 필요한 것만 둔다'], ['옆 통로로 밀어 놓는다', '거기도 사람이 다닌다']],
    rule: '통로와 바닥에 물건을 두지 않는다.', why: '걸려 넘어지기 쉽고, 급할 때 대피도 늦어진다.', accident: '가방에 걸려 넘어졌다' },
  smell: { g: '약품', ttl: 14, say: ['무슨 냄새지', '킁킁'], see: '약품에 코를 대고 냄새를 맡고 있다.',
    right: '손으로 바람을 일으켜 맡게 한다',
    wrong: [['살짝만 들이마시게 한다', '독한 기체는 조금만 마셔도 위험하다'], ['마스크 위로 맡게 한다', '보통 마스크는 기체를 못 막는다'], ['흔들어서 맡게 한다', '흔들면 기체가 더 많이 나온다']],
    rule: '냄새는 손으로 바람을 일으켜 조금만 맡는다.', why: '해로운 기체를 바로 들이마실 수 있다.', accident: '독한 기체를 들이마셨다' },
  taste: { g: '약품', ttl: 10, say: ['설탕물 아냐?', '한 입만'], see: '비커에 든 약품을 맛보려고 한다.',
    right: '당장 내려놓게 한다',
    wrong: [['혀끝만 대 보게 한다', '아주 적은 양도 해로울 수 있다'], ['물에 타서 맛보게 한다', '묽어져도 약품은 약품이다'], ['설탕물이 맞는지 냄새로 확인한다', '냄새로는 안전한지 알 수 없다']],
    rule: '약품은 절대 맛보지 않는다.', why: '물처럼 보여도 해로운 약품일 수 있다.', accident: '약품을 삼켰다' },
  acid: { g: '약품', ttl: 12, say: ['물 좀 넣을게', '묽게 하면 되지'], see: '진한 산에 물을 붓고 있다.',
    right: '멈추고, 물에 산을 조금씩 넣게 한다',
    wrong: [['물을 한꺼번에 붓게 한다', '열이 확 나면서 산이 튄다'], ['뜨거운 물로 바꿔 붓게 한다', '더 세게 끓어 튄다'], ['뚜껑을 닫고 흔들게 한다', '열과 압력 때문에 터질 수 있다']],
    rule: '진한 산을 묽힐 때는 물에 산을 조금씩 넣는다.', why: '산에 물을 부으면 열이 많이 나서 산이 튄다.', accident: '진한 산이 튀었다' },
  label: { g: '약품', ttl: 16, say: ['이거 뭐지', '대충 이거겠지'], see: '이름표 없는 병의 약품을 쓰려고 한다.',
    right: '쓰지 말고 선생님께 알리게 한다',
    wrong: [['색깔을 보고 알아맞힌다', '색이 같아도 다른 약품이 많다'], ['조금만 덜어 시험해 본다', '무엇인지 모르면 조금도 위험하다'], ['이름을 짐작해서 적어 둔다', '다음 사람이 믿고 쓴다']],
    rule: '이름표가 없는 약품은 쓰지 않는다.', why: '무엇인지 모르면 어떻게 반응할지도 모른다.', accident: '모르는 약품이 끓어 넘쳤다' },
  mix: { g: '약품', ttl: 12, say: ['섞으면 무슨 색일까', '폭탄 만들자'], see: '남은 약품을 마음대로 섞고 있다.',
    right: '멈추고 정해진 실험만 하게 한다',
    wrong: [['조금씩만 섞게 한다', '적은 양에서도 독한 기체가 나올 수 있다'], ['창문을 열고 섞게 한다', '환기를 해도 튀거나 터질 수 있다'], ['색이 예쁜 것만 섞게 한다', '색과 위험은 상관이 없다']],
    rule: '약품을 마음대로 섞지 않는다.', why: '독한 기체가 나오거나 갑자기 터질 수 있다.', accident: '섞은 약품에서 독한 연기가 났다' },
  drain: { g: '약품', ttl: 15, say: ['하수구에 버려야지', '물이랑 비슷하잖아'], see: '쓰고 난 약품을 하수구에 버리려고 한다.',
    right: '정해진 폐액통에 모으게 한다',
    wrong: [['물을 틀고 같이 흘려보낸다', '물에 타도 하천이 오염된다'], ['휴지에 적셔 쓰레기통에 버린다', '쓰레기통에서 반응해 불이 날 수 있다'], ['창밖 화단에 버린다', '흙과 식물이 상한다']],
    rule: '쓰고 난 약품은 정해진 폐액통에 버린다.', why: '하수구 안에서 다른 약품과 반응하거나 물을 오염시킨다.', accident: '하수구에서 이상한 기체가 올라왔다' },
  back: { g: '약품', ttl: 16, say: ['아까우니까 다시', '조금 남았네'], see: '쓰고 남은 약품을 원래 병에 도로 붓고 있다.',
    right: '따로 모으고 도로 붓지 않게 한다',
    wrong: [['깨끗해 보이면 붓게 한다', '눈으로는 섞인 것을 알 수 없다'], ['거름종이에 걸러서 붓는다', '녹아 있는 것은 걸러지지 않는다'], ['옆 모둠 병에 붓는다', '옆 모둠 약품까지 못 쓰게 된다']],
    rule: '덜어 낸 약품은 원래 병에 도로 넣지 않는다.', why: '병 안의 약품 전체가 오염되거나 반응할 수 있다.', accident: '시약병이 통째로 못 쓰게 됐다' },
  fuel: { g: '불과 열', lit: 1, fire: 1, ttl: 10, say: ['알코올 다 떨어졌다', '조금만 더 붓자'], see: '불이 켜진 램프에 알코올을 붓고 있다.',
    right: '불을 끄고 식힌 뒤에 붓게 한다',
    wrong: [['조금씩 천천히 붓게 한다', '불꽃이 알코올 병까지 타고 올라온다'], ['깔때기를 대고 붓게 한다', '깔때기가 있어도 불은 옮겨붙는다'], ['멀리서 부어 넣게 한다', '흘린 알코올에 불이 붙는다']],
    rule: '알코올은 램프의 불을 끄고 식힌 뒤에 채운다.', why: '알코올 증기에 불이 붙어 병까지 번진다.', accident: '알코올 병에 불이 옮겨붙었다' },
  light: { g: '불과 열', lit: 1, fire: 1, ttl: 12, say: ['불 좀 빌려줘', '이러면 빨라'], see: '램프를 기울여 다른 램프에 불을 붙이고 있다.',
    right: '내려놓고 점화기로 켜게 한다',
    wrong: [['조금만 기울이게 한다', '조금 기울여도 알코올이 샐 수 있다'], ['둘이 같이 잡고 하게 한다', '쏟아지면 둘 다 다친다'], ['종이에 불을 옮겨 켜게 한다', '불붙은 종이는 금방 손까지 탄다']],
    rule: '램프끼리 맞대어 불을 붙이지 않는다.', why: '기울인 램프에서 알코올이 쏟아지면 불이 번진다.', accident: '쏟아진 알코올에 불이 붙었다' },
  away: { g: '불과 열', lit: 1, fire: 1, cap: 1, ttl: 14, say: ['이것만 보고', 'ㅋㅋㅋ 이거 봐'], see: '불을 켜 둔 채 휴대폰을 보고 있다.',
    right: '휴대폰을 넣고 불부터 끄게 한다',
    wrong: [['가끔 쳐다보게 한다', '불은 한눈판 사이에 번진다'], ['불을 약하게 해 두게 한다', '약한 불도 옮겨붙는다'], ['옆 친구한테 봐 달라고 한다', '옆 친구도 자기 실험을 하고 있다']],
    rule: '불을 켜 두고 자리를 뜨거나 딴짓하지 않는다.', why: '넘치거나 옮겨붙어도 바로 막을 수 없다.', accident: '안 보는 사이 불이 번졌다' },
  hot: { g: '불과 열', ttl: 12, say: ['다 식었겠지', '옮겨야 되는데'], see: '방금 가열한 비커를 맨손으로 잡으려고 한다.',
    right: '내열 장갑이나 집게를 쓰게 한다',
    wrong: [['소매를 늘여 잡게 한다', '얇은 천으로는 열을 못 막는다'], ['빨리 옮기게 한다', '뜨거워서 놓치면 깨진다'], ['찬물을 끼얹어 식힌다', '뜨거운 유리가 갑자기 식으면 깨진다']],
    rule: '가열한 기구는 맨손으로 만지지 않는다.', why: '뜨거운 유리는 차가운 유리와 똑같아 보인다.', accident: '뜨거운 비커에 손을 데었다' },
  crack: { g: '유리와 도구', ttl: 16, say: ['아직 쓸 만한데', '살짝 금 갔네'], see: '금이 간 비커로 실험하려고 한다.',
    right: '성한 비커로 바꾸게 한다',
    wrong: [['금 간 데를 테이프로 붙인다', '열을 받으면 그대로 깨진다'], ['찬물만 담아 쓰게 한다', '찬물 무게에도 깨질 수 있다'], ['금 간 쪽을 돌려놓고 쓴다', '돌려도 금은 그대로다']],
    rule: '금이 가거나 이가 빠진 유리 기구는 쓰지 않는다.', why: '가열하거나 힘을 주면 갑자기 깨진다.', accident: '비커가 깨지면서 쏟아졌다' },
  stir: { g: '유리와 도구', ttl: 17, say: ['저을 게 없네', '온도도 재고 좋지'], see: '온도계로 용액을 젓고 있다.',
    right: '유리 막대로 젓게 한다',
    wrong: [['살살 젓게 한다', '온도계 끝은 얇아서 살살 저어도 깨진다'], ['거꾸로 들고 젓게 한다', '손에 약품이 묻고 온도계도 상한다'], ['손가락으로 젓게 한다', '약품이 피부에 닿는다']],
    rule: '온도계로 용액을 젓지 않는다.', why: '끝부분 유리가 얇아서 부딪히면 깨진다.', accident: '온도계가 깨졌다' },
  pipe: { g: '유리와 도구', ttl: 11, say: ['빨대 같다', '쭉 빨면 되지'], see: '피펫을 입으로 빨아 약품을 올리고 있다.',
    right: '피펫 필러를 끼워 쓰게 한다',
    wrong: [['조금만 빨게 한다', '눈금을 넘기는 건 순간이다'], ['숨을 참고 빨게 한다', '숨을 참아도 약품은 올라온다'], ['긴 피펫으로 바꾼다', '길어도 입으로 들어올 수 있다']],
    rule: '피펫은 입으로 빨지 않고 필러를 쓴다.', why: '약품이나 증기가 입으로 들어온다.', accident: '약품이 입에 들어갔다' },
  wet: { g: '유리와 도구', ttl: 11, say: ['콘센트 어디 있지', '손 좀 젖으면 어때'], see: '젖은 손으로 플러그를 꽂으려고 한다.',
    right: '손을 완전히 말리고 꽂게 한다',
    wrong: [['한 손으로만 잡게 한다', '한 손이어도 감전된다'], ['플러그 끝을 잡게 한다', '쇠 부분에 더 가까워진다'], ['빨리 꽂게 한다', '감전은 순간이다']],
    rule: '젖은 손으로 전기 기구를 만지지 않는다.', why: '물기를 타고 전기가 흘러 감전될 수 있다.', accident: '전기가 찌릿 올랐다' },
  spill: { g: '유리와 도구', sweep: 1, ttl: 15, say: ['물 쏟았다', '마르겠지 뭐'], see: '바닥에 물을 쏟고 그대로 두었다.',
    right: '주변에 알리고 바로 닦게 한다',
    wrong: [['마를 때까지 둔다', '마르기 전에 누가 미끄러진다'], ['종이로 덮어 둔다', '젖은 종이는 더 미끄럽다'], ['발로 문질러 편다', '젖은 바닥만 넓어진다']],
    rule: '바닥에 쏟은 물은 바로 닦는다.', why: '젖은 바닥에서 유리 기구를 들고 넘어지면 크게 다친다.', accident: '젖은 바닥에서 미끄러졌다' },
  eye: { g: '다쳤을 때', sink: 1, ttl: 9, say: ['아 눈!', '눈이 안 떠져'], see: '눈에 약품이 들어갔다.',
    right: '세척대로 데려가 물로 눈을 씻긴다',
    wrong: [['손으로 비비게 한다', '비비면 눈이 더 상한다'], ['눈을 꼭 감고 기다리게 한다', '약품이 눈 안에 그대로 남는다'], ['안약을 넣어 준다', '씻어 내는 게 먼저다']],
    rule: '눈에 약품이 들어가면 바로 흐르는 물로 충분히 씻는다.', why: '빨리 씻을수록 덜 다친다. 씻으면서 선생님을 부른다.', accident: '눈이 빨갛게 부었다' },
  burn: { g: '다쳤을 때', sink: 1, ttl: 11, say: ['앗 뜨거', '데었어 데었어'], see: '뜨거운 유리에 손을 데었다.',
    right: '세척대로 데려가 찬물에 식힌다',
    wrong: [['얼음을 바로 대 준다', '얼음은 덴 피부를 더 상하게 할 수 있다'], ['치약을 발라 준다', '열이 안 빠지고 상처가 덧난다'], ['입으로 불어 준다', '그걸로는 피부 속 열이 안 식는다']],
    rule: '데었을 때는 바로 흐르는 찬물에 식힌다.', why: '피부 속에 남은 열을 빼야 덜 다친다. 그다음 보건실에 간다.', accident: '물집이 크게 잡혔다' },
  sleeve: { g: '다쳤을 때', fire: 1, ttl: 8, say: ['불! 불!', '소매에 붙었어!'], see: '옷소매에 불이 붙었다.',
    right: '못 뛰게 하고 방화 담요로 덮는다',
    wrong: [['세척대로 뛰어가게 한다', '뛰면 바람을 받아 불이 커진다'], ['손으로 털어 끈다', '손까지 데고 불도 잘 안 꺼진다'], ['부채질해서 끈다', '바람은 불을 키운다']],
    rule: '옷에 불이 붙으면 뛰지 말고, 담요로 덮거나 바닥에 굴러 끈다.', why: '뛰면 불이 커진다. 공기를 막아야 꺼진다.', accident: '불이 옷에 번졌다' }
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

/* ───────── 상황별 자세와 소품 ───────── */
// [왼팔 x, 왼팔 z, 오른팔 x, 오른팔 z, 숙임, 고개, 떨림 속도, 떨림 크기, 몸 방향]
const POSES = {
  hair: [-.9, .1, -1, -.1, .5, .15, 1, .1, 0], food: [-1.3, .2, -1.9, -.45, .05, 0, 4, .3, 0], bag: [-.3, 0, -1.3, .5, 0, 0, 1, .1, .7],
  smell: [-.8, 0, -2, -.5, .18, .3, 2, .06, 0], taste: [-.6, 0, -1.7, -.4, 0, -.15, 2, .1, 0], acid: [-1, .2, -1.7, -.25, .12, .15, 3, .06, 0],
  label: [-.7, .1, -1.8, -.2, .05, .05, 2, .15, 0], mix: [-1.7, .2, -1.7, -.2, .1, .1, 5, .25, 0], drain: [-.7, 0, -1.5, .35, .15, .15, 2, .08, .5], back: [-1, .2, -1.7, -.2, .15, .2, 2, .06, 0],
  fuel: [-.8, 0, -1.7, -.6, .15, .15, 2, .06, 0], light: [-.8, 0, -1.6, -.55, .15, .15, 3, .06, 0], away: [-.9, .3, -1.75, -.4, .1, .35, 1, .04, -.9], hot: [-.9, 0, -1.25, -.15, .3, .2, 3, .15, 0],
  crack: [-1.2, .2, -1.2, -.2, .15, .25, 1, .08, 0], stir: [-.8, 0, -1.45, -.25, .15, .25, 7, .12, 0], pipe: [-.8, 0, -1.9, -.55, .1, .1, 1, .04, 0], wet: [-1.2, 0, -1.5, .1, .1, .1, 5, .1, .4], spill: [-2.3, .5, -2.3, -.5, 0, .2, 2, .06, .7],
  eye: [-2.35, .5, -2.35, -.5, .25, .3, 9, .12, 0], burn: [-1.3, .4, -1.9, 0, .1, .1, 13, .4, 0], sleeve: [-1.7, -.5, -1.5, .5, -.1, -.1, 15, .5, 0]
};
const beaker = (p, c, x = 0, y = 0, z = 0, k = 1) => { const g = group(p, x, y, z); g.scale.setScalar(k); add(g, cyl(.15, .14, .34, 8), glassy('#e4eeee', .5), 0, .17); add(g, cyl(.13, .125, .18, 8), c, 0, .1); return g; };
const bottle = (p, c, x = 0, y = 0, z = 0) => { const g = group(p, x, y, z); add(g, cyl(.12, .13, .3, 7), c, 0, .15); add(g, cyl(.05, .07, .12, 6), '#2b2b2b', 0, .35); return g; };
const fireball = (p, x, y, z, k = 1) => { const g = group(p, x, y, z); g.scale.setScalar(k); add(g, new THREE.ConeGeometry(.13, .4, 5), glow('#ff8b2b'), 0, .18).castShadow = false; add(g, new THREE.ConeGeometry(.07, .24, 5), glow('#ffe27a'), 0, .12, .06).castShadow = false; return g; };
// 손에 든 물건은 팔 각도만큼 되돌려 세운 뒤 tilt만큼 기울인다
const hold = (st, kind, tilt = 0, arm = 1, roll = 0) => { const g = group(st.s.arms[arm], arm ? .03 : -.03, -.55, 0); g.rotation.set(-POSES[kind][arm ? 2 : 0] - POSES[kind][4] + tilt, 0, roll); return group(g, 0, -.12, 0); };
const PROPS = {
  hair: st => { const g = group(st.s.head), c = st.hair; for (const s of [-1, 1]) { add(g, box(.15, .75, .26), c, s * .36, -.3, .05); add(g, box(.11, .6, .1), c, s * .27, -.32, .3); } add(g, box(.66, .8, .16), c, 0, -.3, -.3); return [g]; },
  food: st => { const g = hold(st, 'food', 0, 0); add(g, box(.36, .46, .13), '#c8392f', 0, .22); add(g, box(.37, .15, .135), '#f0d264', 0, .24); const c = hold(st, 'food'); add(c, ico(.08), '#e6b64f', 0, .16); return [g, c]; },
  bag: st => { const g = group(st.d, 2.1, 0, .1); add(g, box(.62, .34, .75), '#8a3f3a', 0, .2).rotation.y = .5; add(g, box(.36, .2, .4), '#a65a50', .05, .42, .05).rotation.y = .5; add(g, box(.42, .3, .5), '#4c5b72', -.2, .18, .75).rotation.y = -.4; return [g]; },
  smell: st => [beaker(hold(st, 'smell'), '#8fae4a')], taste: st => [beaker(hold(st, 'taste', -.45), '#e2b84a', 0, 0, .06, 1.25)],
  acid: st => [beaker(hold(st, 'acid', .9), '#a9cfe0'), beaker(st.d, '#d9b52f', .32, 1, -.2, 1.15)],
  label: st => [bottle(hold(st, 'label'), '#7b4a24')], mix: st => [beaker(hold(st, 'mix', .5), '#b8453f'), beaker(hold(st, 'mix', .5, 0), '#4f7fb5'), beaker(st.d, '#7a4a86', .3, 1, -.15, 1.2)],
  drain: st => [beaker(hold(st, 'drain', .8), '#6d6b3a')], back: st => [beaker(hold(st, 'back', .9), '#c97b45'), bottle(st.d, '#7b4a24', .32, 1, -.15)],
  fuel: st => { const g = hold(st, 'fuel', 1); add(g, cyl(.12, .13, .36, 7), glassy('#dfe9ee', .8), 0, .16); add(g, cyl(.05, .09, .12, 6), '#dfe3e0', 0, .4); add(g, box(.16, .13, .02), '#c8232c', 0, .16, .13); return [g]; },
  light: st => { const g = hold(st, 'light', .75); add(g, cyl(.12, .2, .2, 7), glassy('#c3cfd6', .8), 0, .1); add(g, cyl(.06, .08, .1, 6), '#f4f0e4', 0, .24); fireball(g, 0, .28, 0, .8); return [g]; },
  away: st => { const g = hold(st, 'away', -.35); add(g, box(.2, .36, .04), '#1f2123', 0, .16); add(g, box(.17, .3, .045), glow('#a9cbe6'), 0, .16, -.004); return [g]; },
  hot: st => { const g = group(st.d, .3, 1, -.28); add(g, cyl(.19, .18, .4, 8), glow('#d9653f'), 0, .2); add(g, cyl(.2, .2, .04, 8), '#e4eeee', 0, .41); return [g]; },
  crack: st => { const g = beaker(st.d, '#a9cfe0', .28, 1, -.1, 1.7); for (const [x, y, a] of [[0, .27, .5], [.02, .2, -.6], [-.01, .12, .5]]) add(g, box(.018, .1, .01), '#1d1f20', x, y, .155).rotation.z = a; return [g]; },
  stir: st => { const g = hold(st, 'stir', .25); add(g, cyl(.018, .018, .75, 5), '#f4f2ea', 0, -.05); add(g, cyl(.03, .03, .1, 5), '#c8232c', 0, -.42); return [g, beaker(st.d, '#6fa8a0', .32, 1, -.2, 1.25)]; },
  pipe: st => { const g = group(st.s.head, 0, -.16, .34); const p = add(g, cyl(.022, .014, .8, 5), '#e4eeee', 0, -.17, .33); p.rotation.x = -1.1; add(g, cyl(.025, .02, .3, 5), '#c8505c', 0, -.27, .53).rotation.x = -1.1; return [g, beaker(st.d, '#c8505c', .05, 1, -.3, 1)]; },
  wet: st => { const g = hold(st, 'wet', 1.4); g.scale.setScalar(1.7); add(g, box(.17, .2, .13), '#2b2d2f', 0, .1); for (const x of [-.045, .045]) add(g, cyl(.016, .016, .12, 5), '#d8c27a', x, .26); const c = group(st.d, .95, .5, .6); c.scale.setScalar(1.3); add(c, box(.3, .3, .05), '#f4f2ea'); for (const x of [-.05, .05]) add(c, box(.04, .05, .06), '#2b2d2f', x, 0, .01); return [g, c]; },
  spill: st => { const g = group(st.d, 2.1, .045, .3); for (const [x, z, k] of [[0, 0, .62], [.35, .5, .36], [-.3, -.5, .4], [-.35, .55, .2]]) { const m = add(g, cyl(k, k, .02, 9), glassy('#5fa3c4', .75), x, 0, z); m.scale.z = .8; } return [g]; },
  burn: st => [add(st.s.arms[1], ico(.15), glow('#e0402f'), .03, -.48, .02)],
  sleeve: st => [fireball(st.s.arms[1], .08, -.3, .05, 1.2), fireball(st.s.arms[1], -.05, -.12, .08, .8)]
};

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
  const st = { i, name: look.name, hair: look.hair, props: {}, say: 0, x, z, d, s, lamp, flame, cap, fl, tube, stain, shards, home, el, mode: 'home', hz: null, cool: 0, fire: 0, seed: rand(0, 9), path: [] };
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
function goStation(st) { if (G.on && !G.busy) path = st.mode === 'follow' ? goSink() : findPath(player.g.position, (x, z) => stDist(st, { x, z }) < .7 && !(HAZARDS[st.hz?.kind]?.aisle && x < st.x)); }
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
let deck = []; // 안 나온 상황 더미
function spawn() {
  const active = stations.filter(s => s.hz), t = 1 - G.time / ROUND, max = 2 + (t > .3) + (t > .65) + (G.period > 2);
  if (active.length >= max) return;
  const open = stations.filter(s => !s.hz && s.mode === 'home' && s.cool <= 0); if (!open.length) return;
  if (!deck.length) deck = shuffle([...KINDS]);
  const at = deck.findIndex(k => k !== G.last && !active.some(s => s.hz.kind === k) && !(HAZARDS[k].sink && active.some(s => HAZARDS[s.hz.kind].sink))); if (at < 0) return;
  const kind = deck.splice(at, 1)[0], h = HAZARDS[kind], st = pick(open);
  const ttl = h.ttl * Math.max(.65, 1 - .1 * (G.period - 1)); G.last = kind;  if (PROPS[kind]) st.props[kind] ||= PROPS[kind](st);
 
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
  if (HAZARDS[k].sink) { st.mode = 'follow'; st.hz.left = st.hz.ttl = 15; G.trail = [player.g.position.clone()]; toast('따라온다. 세척대로!'); beep([[523, 0, .12], [659, .1, .2]]); return; }
  $('opt' + n).className = 'yes'; G.busy = { st, t: 0, len: HAZARDS[k].sweep ? 1.1 : .7 }; broom.visible = !!HAZARDS[k].sweep;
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
  st.fire = h.fire ? 5 : 0; const at = { x: st.x, y: 1.4, z: st.z };
  puff(at, h.fire ? ['#ff8b2b', '#ffd05a', '#e23f2a'] : k === 'glass' ? ['#c9f3ff'] : ['#9be03f', '#ff5b3b'], 16, { up: 5, spread: 2.6, size: .16 });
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
const FIZZ = { smell: ['#b9cf7a', 4], mix: ['#a678b4', 9], acid: ['#e3cf6a', 8], hot: ['#f4f2ea', 6], wet: ['#6fb4d6', 6], sleeve: ['#ff8b2b', 14], burn: ['#f4f2ea', 3], away: ['#f4f2ea', 4], drain: ['#8d8b52', 5] };
function fizz(st, k, dt) { const f = FIZZ[k]; if (!f || Math.random() > dt * f[1]) return; const o = st.props[k]?.at(-1); if (!o) return; const p = o.getWorldPosition(new THREE.Vector3()); puff({ x: p.x, y: p.y + .35, z: p.z }, [f[0]], 1, k === 'wet' || k === 'drain' ? { up: .3, spread: .3, size: .05, life: .6 } : { up: 1.1, spread: .35, size: .08, life: .9, grav: -.2 }); }
function pose(st, t, dt) {
  const { s, hz } = st, k = st.mode === 'home' ? hz?.kind : null, w = t * 2 + st.seed, e = Math.min(1, dt * 9);
  const to = (o, x, y, z) => { o.rotation.x += (x - o.rotation.x) * e; o.rotation.y += (y - o.rotation.y) * e; o.rotation.z += (z - o.rotation.z) * e; };
  const [L, Rr] = s.arms, late = hz ? 1 - hz.left / hz.ttl : 0;
  let gx = st.home.x, gz = st.home.z, crouch = 0, ry = 0;
  st.tube.visible = k === 'tube'; st.shards.visible = k === 'glass'; st.stain.visible = hz?.kind === 'chem';
  for (const p in st.props) for (const o of st.props[p]) o.visible = hz?.kind === p;
  s.goggles.position.y += ((k === 'goggles' || hz?.kind === 'eye' ? .34 : 0) - s.goggles.position.y) * e; s.goggles.rotation.x = -s.goggles.position.y * 1.3;
  let lean = .08, nod = Math.sin(w * .6) * .08;
  if (st.mode !== 'home') { to(L, -.3, 0, -.1); to(Rr, -1.5, 0, 0); to(s.top, .05, 0, 0); to(s.head, 0, 0, 0); }
  else if (k === 'goggles') { to(L, -2.4, 0, .55 + Math.sin(w * 4) * .12); to(Rr, -1, 0, 0); }
  else if (k === 'tube') { const side = st.i % 3 === 2 ? -1 : 1; ry = side * .9; to(L, -.9, 0, 0); to(Rr, -1.75 + Math.sin(w * 6) * .05 * (1 + late * 2), 0, 0); if (Math.random() < dt * (3 + late * 9)) { const p = st.tube.getWorldPosition(new THREE.Vector3()); puff({ x: p.x + side * .35, y: p.y, z: p.z + .2 }, ['#ff8b6b', '#fff'], 1, { up: 1.4, spread: .5, size: .07, grav: 1 }); } }
  else if (k === 'lamp') { lean = .42; nod = .1; to(L, -.6, 0, -.2); to(Rr, -.6, 0, .2); if (Math.sin(w * 2) > .5 && Math.random() < dt * 12) puff({ x: st.x, y: 1.5, z: st.z - .3 }, ['#ffffff', '#d9f0ef'], 1, { up: .1, spread: .4, size: .08, life: .5, grav: 0 }); }
  else if (k === 'chem') { to(L, -1.5 + Math.sin(w * 9) * .3, 0, .3); to(Rr, -1.9 + Math.sin(w * 11) * .4, 0, .3); nod = Math.sin(w * 7) * .15; }
  else if (k === 'glass') { gx = st.x + 2.05; gz = st.z - .35; crouch = .24; lean = .7; to(L, -1, 0, 0); to(Rr, -1.1 + Math.sin(w * 2) * .25, 0, 0); }
  else if (k === 'run') { gx = st.x + 2.05; gz = st.z - .3 + Math.sin(t * 2.6) * 1.1; ry = Math.cos(t * 2.6) > 0 ? 0 : Math.PI; lean = .2; to(L, Math.sin(t * 13), 0, 0); to(Rr, -Math.sin(t * 13), 0, 0); s.legs.forEach((l, i) => l.rotation.x = Math.sin(t * 13) * (i ? .8 : -.8)); }
  else if (POSES[k]) { const [lx, lz, rx, rz, le, no, sp, am, ro] = POSES[k], j = Math.sin(w * sp) * am; to(L, lx + j * .6, 0, lz); to(Rr, rx + j, 0, rz); lean = le; nod = no; ry = ro; fizz(st, k, dt); }
  else { to(L, -1.05 + Math.sin(w) * .15, 0, .15); to(Rr, -1.15 + Math.sin(w * 1.3 + 1) * .2, 0, -.1); ry = Math.sin(w * .3) * .25; }
  if (st.mode === 'home') { const dx = gx - s.g.position.x, dz = gz - s.g.position.z; s.g.position.x += dx * e * .7; s.g.position.z += dz * e * .7; s.g.position.y = 0; to(s.top, lean, 0, 0); to(s.head, nod, Math.sin(w * .4) * .2, 0); s.g.rotation.y += (ry - s.g.rotation.y) * e; }
  s.top.position.y += (.5 - crouch - s.top.position.y) * e; for (const l of s.legs) l.scale.y = .999 - (.5 - s.top.position.y) * 1.6, l.position.y = .55 - (.5 - s.top.position.y);
  s.mouth.scale.set(k === 'lamp' ? .6 : 1, hz && k !== 'goggles' ? 3 : 1, 1);
  // 불꽃
  const lit = st.i % 2 === 0 || !!HAZARDS[k]?.lit; st.flame.visible = lit && !st.capT; st.flame.scale.setScalar((k === 'lamp' || k === 'away' || k === 'fuel' ? 1.3 + late * 1.6 : 1) * (1 + Math.sin(t * 13 + st.seed) * .1)); st.flame.rotation.x = k === 'lamp' && Math.sin(w * 2) > .3 ? .6 : 0;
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
    if (b.t >= b.len) { G.busy = null; broom.visible = false; if (HAZARDS[b.st.hz.kind].cap) b.st.capT = 2.5; solve(b.st); } }
  else {
    let dx = (keys.has('d') ? 1 : 0) - (keys.has('a') ? 1 : 0), dz = (keys.has('s') ? 1 : 0) - (keys.has('w') ? 1 : 0);
    if (dx || dz) { path = []; const n = 5.4 * dt / Math.hypot(dx, dz), ox = p.x, oz = p.z; if (!solid(p.x + dx * n, p.z)) p.x += dx * n; if (!solid(p.x, p.z + dz * n)) p.z += dz * n; moving = p.x !== ox || p.z !== oz; turn(player.g, dx, dz, dt); }
    else moving = follow(player.g, path, 5.4, dt, true);
  }
  const sw = stride(player, dt, moving); player.arms[0].rotation.x = held ? -1.2 : -sw; player.arms[1].rotation.x = held ? -1 + Math.sin(G.busy ? G.busy.t * 16 : 0) * .4 : sw;
  // 위험
  G.spawn -= dt; if (G.spawn <= 0) { spawn(); const t = 1 - G.time / ROUND; G.spawn = (5.2 - 2.4 * t) / (1 + .15 * (G.period - 1)) * rand(.85, 1.15); }
  let near = null, nd = .95;
  for (const st of stations) { st.cool -= dt; if (!st.hz || st.mode !== 'home') continue; const d = Math.min(stDist(st, p), HAZARDS[st.hz.kind].aisle ? Math.hypot(p.x - st.x - 2.05, p.z - st.z - .2) - .9 : 9); if (d < nd) { nd = d; near = st; } }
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
$('ruleList').innerHTML = [...new Set(KINDS.map(k => HAZARDS[k].g))].map(g => `<h3>${g}</h3>` + KINDS.filter(k => HAZARDS[k].g === g).map(k => `<li><b>${HAZARDS[k].rule}</b><span>${HAZARDS[k].why}</span></li>`).join('')).join('');

player.g.position.set(-2.5, 0, .8); goHome(); requestAnimationFrame(frame);
window.labGame = { HAZARDS, PROPS, POSES, G, stations, player, goStation, choose, step, start }; // 점검용
}
