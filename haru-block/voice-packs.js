/* 🎙️ 잔소리 스케줄러 — 목소리 잔소리 팩 52종 (v11)
   지역 가족 24 · 외국어 10 · 캐릭터·상황 16 · 막내 동생 2 = 52종
   전부 기기 안에서만 쓰는 글 데이터입니다(서버비 0원 · 외부 전송 없음).

   팩 한 개의 모양
     id, group(family·lang·character·little), region, name, short, emoji, lang,
     gender('f'·'m'), ttsHint(권장 보이스 이름), rate, pitch, voiceTag, voiceChip,
     color, desc, audioUrl, lines[4]

   voiceTag — 솔직한 구분
     'natural'      표준어·외국어를 기기 TTS가 깔끔하게 읽어 줍니다.
     'beta-accent'  사투리 억양·어르신/아이 음색은 기기 TTS가 완전히 따라 하지는 못하고
                    글자와 말투 맛 위주로 들립니다. (추후 고음질 MP3로 교체 예정)
   voiceChip — 화면에 보여 주는 친근한 이름 ('자연 목소리' · '사투리 글자 팩' · '캐릭터 말투')

   audioUrl — 기본 null. 나중에 팩별 MP3 주소를 여기에 한 줄로 넣으면
              기기 TTS 대신 그 MP3를 먼저 재생합니다(MP3가 없을 때는 TTS로 자동 폴백).

   lines[0..3] = [① 시작 5분 전 예고, ② 정각 출동, ③ 미완료·지연 재알림, ④ 완료 칭찬]
   각 단계마다 2문장(변형)이 있고, 그날그날 다른 문장이 골라집니다.
   글 안의 {task} 는 그때의 할 일(블록 이름), {label} 는 상황 이름으로 바뀝니다.
   외국어 팩은 {task} 자리에 그 언어의 할 일 낱말(아래 LANG_TASK_WORDS)이 들어갑니다. */
(function () {
  'use strict';

  var GROUPS = [
    { id: 'all',       name: '전체',      count: 52 },
    { id: 'family',    name: '지역 가족', count: 24 },
    { id: 'lang',      name: '외국어',    count: 10 },
    { id: 'character', name: '캐릭터',    count: 16 },
    { id: 'little',    name: '막내 동생', count: 2 }
  ];

  /* 외국어 팩의 {task} 자리 낱말 — 상황(catId)마다 그 언어로 자연스러운 말 */
  var LANG_TASK_WORDS = {
    'en-US': { wake: 'wake-up time', school: 'school prep', water: 'water break', homework: 'homework', reading: 'reading time', screenoff: 'screen-off time', tidy: 'tidy-up time', teeth: 'teeth time', sleep: 'bedtime', math: 'math', exercise: 'exercise time' },
    'en-GB': { wake: 'wake-up time', school: 'school prep', water: 'water break', homework: 'homework', reading: 'reading', screenoff: 'screen-off time', tidy: 'tidy-up time', teeth: 'teeth time', sleep: 'bedtime', math: 'maths', exercise: 'exercise' },
    'ja-JP': { wake: '起床', school: '登校の準備', water: '水分補給', homework: '宿題', reading: '読書', screenoff: '画面オフ', tidy: '部屋のかたづけ', teeth: '歯みがき', sleep: 'ねんね', math: '算数', exercise: '運動' },
    'zh-CN': { wake: '起床', school: '上学准备', water: '喝水', homework: '写作业', reading: '读书', screenoff: '关掉屏幕', tidy: '收拾房间', teeth: '刷牙', sleep: '睡觉', math: '数学', exercise: '运动' },
    'es-ES': { wake: 'el despertar', school: 'la preparación para el cole', water: 'el vaso de agua', homework: 'la tarea', reading: 'la lectura', screenoff: 'el descanso de pantallas', tidy: 'el orden de la habitación', teeth: 'el cepillado de dientes', sleep: 'el sueño', math: 'la clase de mates', exercise: 'el ejercicio' },
    'fr-FR': { wake: 'le réveil', school: "les préparatifs d'école", water: "le verre d'eau", homework: 'les devoirs', reading: 'la lecture', screenoff: 'la pause écrans', tidy: 'le rangement de la chambre', teeth: 'le brossage des dents', sleep: 'le dodo', math: 'les maths', exercise: 'le sport' },
    'de-DE': { wake: 'das Aufstehen', school: 'die Schulsachen', water: 'das Wassertrinken', homework: 'die Hausaufgaben', reading: 'das Lesen', screenoff: 'die Bildschirm-Pause', tidy: 'das Aufräumen', teeth: 'das Zähneputzen', sleep: 'das Schlafengehen', math: 'Mathe', exercise: 'die Bewegung' },
    'ru-RU': { wake: 'вставать', school: 'собираться в школу', water: 'пить воду', homework: 'делать домашнее задание', reading: 'читать', screenoff: 'выключать экран', tidy: 'убирать комнату', teeth: 'чистить зубы', sleep: 'ложиться спать', math: 'заниматься математикой', exercise: 'делать зарядку' },
    'it-IT': { wake: 'la sveglia', school: 'i preparativi per la scuola', water: "il bicchiere d'acqua", homework: 'i compiti', reading: 'la lettura', screenoff: 'la pausa dagli schermi', tidy: 'il riordino della stanza', teeth: 'il lavaggio dei denti', sleep: 'la nanna', math: 'la matematica', exercise: 'il movimento' },
    'vi-VN': { wake: 'thức dậy', school: 'chuẩn bị đi học', water: 'uống nước', homework: 'làm bài tập', reading: 'đọc sách', screenoff: 'tắt màn hình', tidy: 'dọn phòng', teeth: 'đánh răng', sleep: 'đi ngủ', math: 'học toán', exercise: 'tập thể dục' }
  };

  var PACKS = [
    /* ══════════════ ① 지역별 가족 24종 ══════════════ */
    /* ── 서울·표준 4 ── */
    {
      id: 'fam-seoul-mom', group: 'family', region: 'seoul', regionName: '서울·표준',
      name: '서울 엄마', short: '서울 엄마', emoji: '👩', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-assistant-3', rate: 1.0, pitch: 1.08, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#E8892B', desc: '또렷하고 현실적인 표준어 엄마 잔소리',
      audioUrl: null,
      lines: [
        ['5분 뒤에 {task} 시작이야. 지금 손 풀고 책상에 앉아 둘까?', '5분 뒤면 {task} 할 시간이니까 미리 공책부터 펴 놓자.'],
        ['{task} 시간이에요. 연필 잡고 첫 번째 것부터 차분히 시작해 보자.', '자, 이제 {task} 시작하자. 오늘은 알람 한 번에 출발해 볼까?'],
        ['아직 {task} 안 했지? 딴 데 보지 말고 지금 바로 앉아.', '어라, 아직 안 시작했네. {task} 금방 되잖아. 지금 바로 앉자.'],
        ['우와, {task} 다 끝냈네! 오늘 스스로 해낸 거 칭찬해 줄게.', '{task} 끝! 시작할 때보다 끝난 지금 얼굴이 훨씬 좋아 보이는데?']
      ]
    },
    {
      id: 'fam-seoul-dad', group: 'family', region: 'seoul', regionName: '서울·표준',
      name: '서울 아빠', short: '서울 아빠', emoji: '👨', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-assistant-5', rate: 0.98, pitch: 0.86, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#3F7BD9', desc: '무뚝뚝하지만 정 있는 짧은 표준어 아빠',
      audioUrl: null,
      lines: [
        ['5분 뒤 {task} 한다. 미리 준비해 둬.', '5분 남았다. {task} 준비물부터 꺼내 놓아라.'],
        ['{task} 시작하자. 책상 정리부터.', '{task} 시간이다. 연필 들고 앉아라.'],
        ['아직이야? 시간 없어. 지금 하자고.', '{task} 아직 안 했지? 딴 데 보지 말고 지금 앉아.'],
        ['잘했어. 끝까지 한 게 어디야. 다음 것도 가 보자.', '{task} 끝냈구나. 잘했다. 물 좀 마시고 쉬어라.']
      ]
    },
    {
      id: 'fam-seoul-grandma', group: 'family', region: 'seoul', regionName: '서울·표준',
      name: '서울 할머니', short: '서울 할머니', emoji: '👵', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-storyteller-9', rate: 0.9, pitch: 1.06, voiceTag: 'beta-accent', voiceChip: '캐릭터 말투',
      color: '#D45C9A', desc: '다정하고 넉넉한 서울 할머니',
      audioUrl: null,
      lines: [
        ['우리 강아지, 5분 뒤에 {task} 한대. 물 한 잔 마시고 준비해 둘까?', '아이고 우리 강아지, 곧 {task} 할 시간이란다. 화장실 다녀오렴.'],
        ['자, {task} 할 시간이란다. 천천히 해도 되니까 자리에 앉아 보렴.', '{task} 시간이구나. 공책 펴고 할머니가 옆에 있어 줄게.'],
        ['아직 못 했구나. 어디 아픈 데 있니? 아니면 지금이라도 조금 해 볼까?', '{task} 아직이구나? 우리 강아지, 10분만 먼저 해 보자꾸나.'],
        ['아이고, {task} 다 했네! 우리 강아지 정말 기특하다. 맛있는 거 먹자.', '어머나, {task} 끝냈구나! 할머니가 간식 챙겨 줄게, 이리 오렴.']
      ]
    },
    {
      id: 'fam-seoul-grandpa', group: 'family', region: 'seoul', regionName: '서울·표준',
      name: '서울 할아버지', short: '서울 할아버지', emoji: '👴', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-storyteller-1', rate: 0.86, pitch: 0.8, voiceTag: 'beta-accent', voiceChip: '캐릭터 말투',
      color: '#8A63D2', desc: '허허 웃으며 옛날이야기 하듯 구수한 서울 할아버지',
      audioUrl: null,
      lines: [
        ['허허, 5분 뒤면 {task} 할 시간이지. 책상 좀 정리해 두거라.', '허허, {task} 5분 전이로구나. 마음의 준비부터 해 두거라.'],
        ['{task} 시작하는군. 앉아서 첫 문제부터 차근차근 해 보렴.', '자, {task} 시간이다. 할아버지도 옆에 앉아 있을 테니 해 보거라.'],
        ['아직 안 앉았구나. 시간은 기다려 주지 않는다. 지금 시작해라.', '{task} 아직 안 했구나. 한 문제만이라도 지금 풀어 보거라.'],
        ['오호, {task} 끝냈구나. 허허, 역시 우리 손자는 다르지.', '허허, {task} 마쳤구나. 참 잘했어. 목 좀 축이거라.']
      ]
    },

    /* ── 경상 4 ── */
    {
      id: 'fam-gyeongsang-mom', group: 'family', region: 'gyeongsang', regionName: '경상',
      name: '경상 엄마', short: '경상 엄마', emoji: '👩', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-podcaster-4', rate: 1.08, pitch: 1.1, voiceTag: 'beta-accent', voiceChip: '사투리 글자 팩',
      color: '#D9534F', desc: '시원시원한 경상 사투리, 끝엔 확 웃어 주는 엄마',
      audioUrl: null,
      lines: [
        ['야, 5분 뒤면 {task} 시작이다. 얼른 책상 앞에 앉을 준비해 놔라.', '5분 남았데이. {task} 할 거니까 얼른 공책부터 펴 놔라.'],
        ['{task} 시작이다! 뭐하노, 얼른 앉아서 첫 문제부터 풀어라.', '자, {task} 간다! 연필 잡고 바로 시작해라, 알았지?'],
        ['아직 안 했제? 시간 다 갔는데 뭐하노. 지금 당장 책상 앞에 앉아라.', '얼른 안 해? {task} 아직도 남았단다. 지금 당장 앉아라.'],
        ['오~ {task} 다 했네. 우리 애 오늘 진짜 잘했다! 짱이야.', '아이구, {task} 끝났네! 역시 우리 애는 해 낼 줄 안다.']
      ]
    },
    {
      id: 'fam-gyeongsang-dad', group: 'family', region: 'gyeongsang', regionName: '경상',
      name: '경상 아빠', short: '경상 아빠', emoji: '👨', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-podcaster-9', rate: 1.0, pitch: 0.84, voiceTag: 'beta-accent', voiceChip: '사투리 글자 팩',
      color: '#B8431B', desc: '말수 적고 단호한 경상 아빠, 칭찬도 짧게 툭',
      audioUrl: null,
      lines: [
        ['5분 뒤 {task} 한다. 얼른 준비해라.', '5분 남았다. {task} 책상부터 치워 놔라.'],
        ['시작해라. 앉아서 해야지 딴짓하고 있나?', '{task} 시간이다. 얼른 앉아서 시작해라.'],
        ['아직이노? 빨리 안 해? 지금 시작해라.', '{task} 아직 안 했나? 지금 당장 책상 앞에 앉아라.'],
        ['잘했다. 끝까지 한 거 보니까 좋다. 다음 꺼도 해 봐라.', '{task} 끝냈나. 수고했다. 물 한 잔 마셔라.']
      ]
    },
    {
      id: 'fam-gyeongsang-grandma', group: 'family', region: 'gyeongsang', regionName: '경상',
      name: '경상 할머니', short: '경상 할머니', emoji: '👵', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-storyteller-9', rate: 0.92, pitch: 1.06, voiceTag: 'beta-accent', voiceChip: '사투리 글자 팩',
      color: '#D45C9A', desc: '우리 새끼, 아이고 하며 밥·간식 챙기는 경상 할머니',
      audioUrl: null,
      lines: [
        ['아이고, 우리 새끼. 5분 뒤면 {task} 한대. 얼른 앉아 둬라.', '우리 새끼, 곧 {task} 할 시간이다. 물 한 잔 마시고 앉아라.'],
        ['{task} 할 시간이다. 물 좀 마시고 앉아서 해라, 알았제?', '자, {task} 시작해라. 천천히 해도 되니까 앉아.'],
        ['아직 못 했나? 배고픈 거 아니고? 얼른 앉아서 해 버려라.', '{task} 아직이지? 숙제가 부른다. 얼른 앉아서 해라.'],
        ['아이고, 다 했네! 우리 새끼 기특하다. 맛있는 거 해 줄게.', '우와, {task} 끝냈구나! 우리 새끼 최고다. 이리 와라.']
      ]
    },
    {
      id: 'fam-gyeongsang-grandpa', group: 'family', region: 'gyeongsang', regionName: '경상',
      name: '경상 할아버지', short: '경상 할아버지', emoji: '👴', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-storyteller-1', rate: 0.88, pitch: 0.8, voiceTag: 'beta-accent', voiceChip: '사투리 글자 팩',
      color: '#8A63D2', desc: '허허, 이 사람아 하며 느긋하지만 단호한 경상 할아버지',
      audioUrl: null,
      lines: [
        ['허허, 5분 뒤면 {task} 할 시간이다. 미리 자리 잡아 둬라.', '5분 남았구나. {task} 준비해 놓고 앉아라.'],
        ['{task} 시작해라. 이 사람아, 앉아서 제대로 해 봐라.', '시작이다. 연필 잡고 첫 문제부터 풀어라.'],
        ['아직 안 하고 있노? 지금 시작해라. 시간 한번 잽싸다.', '{task} 아직이노? 지금이라도 앉아서 해라.'],
        ['오, 다 했네. 허허, 역시 우리 손주다. 잘했다.', '{task} 끝냈구나. 고생했다. 어여 앉아서 쉬어라.']
      ]
    },

    /* ── 전라 4 ── */
    {
      id: 'fam-jeolla-mom', group: 'family', region: 'jeolla', regionName: '전라',
      name: '전라 엄마', short: '전라 엄마', emoji: '👩', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-podcaster-4', rate: 1.04, pitch: 1.12, voiceTag: 'beta-accent', voiceChip: '사투리 글자 팩',
      color: '#D45C9A', desc: '아따, 우리 아가 하며 끝을 길게 늘이는 전라 엄마',
      audioUrl: null,
      lines: [
        ['아따, 우리 아가. 5분 뒤면 {task} 시작이잖여. 얼른 준비해 놔라.', '우리 아가, 곧 {task} 할 시간이여. 책상 좀 정리해 놓고 앉아.'],
        ['자, {task} 할 시간이다~ 앉아서 첫 문제부터 해 보자잉.', '아따, {task} 시작이여! 연필 잡고 얼른 앉아 보자.'],
        ['어라, 아직도 안 했어? 지금 당장 앉아서 해라, 응?', '{task} 아직 안 했잖여. 어디서 딴짓하노? 얼른 앉아.'],
        ['아이고 잘했다! {task}을 이렇게 해 버리네~ 우리 아가 최고여!', '아따, {task} 끝났네! 우리 아가 오늘 얼매나 잘했는지 몰라.']
      ]
    },
    {
      id: 'fam-jeolla-dad', group: 'family', region: 'jeolla', regionName: '전라',
      name: '전라 아빠', short: '전라 아빠', emoji: '👨', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-podcaster-9', rate: 1.02, pitch: 0.86, voiceTag: 'beta-accent', voiceChip: '사투리 글자 팩',
      color: '#B8431B', desc: '거시기 아따 하며 능청스럽게 재촉하는 전라 아빠',
      audioUrl: null,
      lines: [
        ['5분 뒤면 {task} 할 시간이래요. 거시기 정리부터 해 놓고 앉아라.', '5분 남았어. {task} 할 거니까 거시기 좀 치워 놓고 있어라.'],
        ['자, {task} 시작하자. 아따, 오늘은 좀 해 보자고~', '{task} 시간이여. 앉아서 첫 문제부터 풀어 보자.'],
        ['아직 안 했제? 어디서 딴짓하노. 얼른 앉아서 해라.', '거시기 아직이네? {task} 빨리 앉아서 해 치워라.'],
        ['오~ 잘했네! 오늘 {task} 제대로 해 버렸네. 장하다, 장해!', '아따, {task} 끝냈구마! 우리 애 장하네. 이리 와라~']
      ]
    },
    {
      id: 'fam-jeolla-grandma', group: 'family', region: 'jeolla', regionName: '전라',
      name: '전라 할머니', short: '전라 할머니', emoji: '👵', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-storyteller-9', rate: 0.9, pitch: 1.06, voiceTag: 'beta-accent', voiceChip: '사투리 글자 팩',
      color: '#D45C9A', desc: '우리 강아지, ~라우 하며 살가운 전라 할머니',
      audioUrl: null,
      lines: [
        ['우리 강아지, 5분 뒤에 {task} 한대요. 물 한 잔 마시고 준비하자요.', '우리 강아지, 곧 {task} 할 시간이여. 화장실 다녀오고 앉아라우.'],
        ['{task} 할 시간이에요. 천천히 앉아서 해 보라우, 알았제?', '자, {task} 시작해 보자요. 우리 강아지 할 수 있제.'],
        ['아직 못 했다요? 배는 고프지 않고? 얼른 앉아서 조금이라도 해 보라우.', '{task} 아직이라우? 지금이라도 얼른 앉아서 해 보라우.'],
        ['아이구, 다 했어라! 우리 강아지 얼마나 기특한지 몰라. 맛있는 거 먹자요.', '아따, {task} 끝냈어라! 고생했어요. 맛난 거 해 줄게요.']
      ]
    },
    {
      id: 'fam-jeolla-grandpa', group: 'family', region: 'jeolla', regionName: '전라',
      name: '전라 할아버지', short: '전라 할아버지', emoji: '👴', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-storyteller-1', rate: 0.86, pitch: 0.82, voiceTag: 'beta-accent', voiceChip: '사투리 글자 팩',
      color: '#8A63D2', desc: '허허 그려 하며 너그럽게 받아 주는 전라 할아버지',
      audioUrl: null,
      lines: [
        ['허허, 5분 뒤면 {task} 할 시간이구나. 미리 책상 정리해 놓고 앉아라.', '허허, {task} 5분 전이구나. 마음 단단히 먹고 앉아라.'],
        ['자, {task} 시작해 보자. 앉아서 차근차근 해 보면 되다.', '자, {task} 시간이여. 오늘도 열심히 해 보자.'],
        ['아직 안 했어? 그려, 지금이라도 얼른 앉아서 해 보자.', '허허, {task} 아직이구나. 지금 앉아서 하면 된다.'],
        ['허허, {task} 다 했구나. 잘도 했네! 오늘 고생 많았다.', '아따, 잘했네! {task} 끝냈으니 허리 좀 펴고 쉬어라.']
      ]
    },

    /* ── 충청 4 ── */
    {
      id: 'fam-chungcheong-mom', group: 'family', region: 'chungcheong', regionName: '충청',
      name: '충청 엄마', short: '충청 엄마', emoji: '👩', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-assistant-3', rate: 0.96, pitch: 1.08, voiceTag: 'beta-accent', voiceChip: '사투리 글자 팩',
      color: '#3E9C74', desc: '느릿하지만 할 말은 하는 ~유 충청 엄마',
      audioUrl: null,
      lines: [
        ['우리 애, 5분 뒤면 {task} 할 시간이유. 얼른 책상 정리해 놓고 앉아.', '곧 {task} 할 거유. 5분 남았으니까 연필부터 챙겨 놔.'],
        ['자, {task} 시작해유. 앉아서 첫 번째 꺼부터 해 보자유.', '{task} 시간이유. 오늘은 차분히 앉아서 해 보자.'],
        ['어라, 아직 안 했지유? 지금이라도 얼른 앉아서 해야지.', '{task} 아직이유? 시간 다 됐어. 얼른 앉아.'],
        ['아이고, 잘했네유! {task} 다 해 버렸구먼. 우리 애 최고유.', '어머, {task} 끝났네유. 오늘 참 기특해.']
      ]
    },
    {
      id: 'fam-chungcheong-dad', group: 'family', region: 'chungcheong', regionName: '충청',
      name: '충청 아빠', short: '충청 아빠', emoji: '👨', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-assistant-5', rate: 0.94, pitch: 0.86, voiceTag: 'beta-accent', voiceChip: '사투리 글자 팩',
      color: '#3F7BD9', desc: '~겨, ~려무나 하며 무던한 충청 아빠',
      audioUrl: null,
      lines: [
        ['5분 뒤면 {task} 할 시간이겨. 미리 준비해 둬라.', '곧 {task} 한다. 5분 있으니까 앉아 있어라.'],
        ['자, {task} 시작하자. 앉아서 차근차근 해 보려무나.', '{task} 시간이겨. 연필 잡고 앉아라.'],
        ['아직 안 했어? 시간 다 갔겨. 지금 얼른 앉아.', '{task} 아직 안 했지? 얼른 앉아서 해라.'],
        ['오, 다 했네. 잘했어. 끝까지 한 거 보기 좋다.', '{task} 끝냈구나. 잘했어. 한숨 돌려라.']
      ]
    },
    {
      id: 'fam-chungcheong-grandma', group: 'family', region: 'chungcheong', regionName: '충청',
      name: '충청 할머니', short: '충청 할머니', emoji: '👵', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-storyteller-9', rate: 0.9, pitch: 1.06, voiceTag: 'beta-accent', voiceChip: '사투리 글자 팩',
      color: '#D45C9A', desc: '~유 그려 하며 천천히 챙겨 주는 충청 할머니',
      audioUrl: null,
      lines: [
        ['우리 강아지, 5분 뒤면 {task} 한대유. 물 좀 마시고 앉아 둘까유?', '우리 강아지, 곧 {task} 시간이유. 준비해 놓고 앉아.'],
        ['{task} 할 시간이유. 천천히 해도 되니까 앉아 보세요.', '자, {task} 한번 해 보세요. 할머니가 지켜볼게유.'],
        ['아직 못 했어유? 배고프지 않고? 얼른 앉아서 해 보세요.', '{task} 아직이유? 지금이라도 앉아서 조금 해 보세요.'],
        ['아이고, {task} 다 했어유? 기특하구먼. 맛있는 거 먹어!', '어머나, {task} 끝냈네유! 우리 강아지 장하구먼.']
      ]
    },
    {
      id: 'fam-chungcheong-grandpa', group: 'family', region: 'chungcheong', regionName: '충청',
      name: '충청 할아버지', short: '충청 할아버지', emoji: '👴', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-storyteller-1', rate: 0.84, pitch: 0.82, voiceTag: 'beta-accent', voiceChip: '사투리 글자 팩',
      color: '#8A63D2', desc: '허허 구먼 하며 아주 느린 호흡의 충청 할아버지',
      audioUrl: null,
      lines: [
        ['허허, 5분 뒤면 {task} 할 때가 됐구먼. 책상 좀 정리해 두거라.', '허허, {task} 5분 전이구먼. 천천히 준비해도 좋다.'],
        ['자, {task} 시작해 보자. 앉아서 천천히 해도 좋다.', '{task} 할 시간이구먼. 앉아서 해 보게.'],
        ['아직 안 앉았어? 그려, 지금부터라도 시작해야지.', '{task} 아직이구먼. 지금이라도 자리 잡고 앉아.'],
        ['허허, 다 했구먼. 잘했어. 우리 손주 참 기특하구나.', '{task} 끝냈구먼. 수고했어. 물 한 잔 마시거라.']
      ]
    },

    /* ── 강원 4 ── */
    {
      id: 'fam-gangwon-mom', group: 'family', region: 'gangwon', regionName: '강원',
      name: '강원 엄마', short: '강원 엄마', emoji: '👩', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-assistant-3', rate: 0.95, pitch: 1.08, voiceTag: 'beta-accent', voiceChip: '사투리 글자 팩',
      color: '#4E7BD9', desc: '얼렁 하고 구수하게 재촉하는 강원 엄마',
      audioUrl: null,
      lines: [
        ['우리 애, 5분 뒤면 {task} 할 시간이래요. 미리 책상 좀 정리해 둬.', '곧 {task} 한다요. 5분 남았으니 공책 펴 놓아라.'],
        ['자, {task} 시작해요. 얼렁 앉아서 첫 번째부터 해 보자요.', '{task} 시간이래요. 연필 잡고 앉아 보자요.'],
        ['아직 안 했나? 시간 다 돼 가는데. 지금 얼렁 앉아야지.', '{task} 아직이지? 지금 얼렁 앉아서 해.'],
        ['아이고 잘했네! {task} 다 했으면 얼른 일어나서 몸 좀 풀어라.', '우와, {task} 끝냈구나! 오늘 참 잘했어.']
      ]
    },
    {
      id: 'fam-gangwon-dad', group: 'family', region: 'gangwon', regionName: '강원',
      name: '강원 아빠', short: '강원 아빠', emoji: '👨', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-assistant-5', rate: 0.96, pitch: 0.84, voiceTag: 'beta-accent', voiceChip: '사투리 글자 팩',
      color: '#3F7BD9', desc: '짧고 단단한, 얼렁 한마디의 강원 아빠',
      audioUrl: null,
      lines: [
        ['5분 뒤 {task} 한다. 미리 준비해 놔라.', '5분 남았다. {task} 할 준비해라.'],
        ['시작하자. 앉아서 해야지, 얼렁.', '{task} 시간이다. 앉아라.'],
        ['아직 안 했나? 지금 바로 앉아라.', '{task} 아직이지? 얼렁 앉아.'],
        ['잘했어. 끝까지 해냈구나. 다음 것도 그렇게 해 봐라.', '{task} 끝냈구나. 수고했다.']
      ]
    },
    {
      id: 'fam-gangwon-grandma', group: 'family', region: 'gangwon', regionName: '강원',
      name: '강원 할머니', short: '강원 할머니', emoji: '👵', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-storyteller-9', rate: 0.9, pitch: 1.06, voiceTag: 'beta-accent', voiceChip: '사투리 글자 팩',
      color: '#D45C9A', desc: '우리 강아지, ~래요 하며 정 많은 강원 할머니',
      audioUrl: null,
      lines: [
        ['우리 강아지, 5분 뒤면 {task} 한대요. 물 한 모금 마시고 앉아 둬라.', '우리 강아지, 곧 {task} 한대. 준비하고 앉아 있거라.'],
        ['{task} 할 시간이래요. 천천히 해도 되니 앉아서 해 보자요.', '자, {task} 시작해 보자요. 할머니가 응원할게.'],
        ['아직 못 했나? 어디 아픈 데 있나? 얼렁 앉아서 조금 해 봐라.', '{task} 아직이구나. 지금이라도 얼렁 앉아 보자.'],
        ['아이고, 다 했네! 우리 강아지 기특하다. 저녁에 맛있는 거 해 줄게.', '어머나, {task} 끝냈네! 장하구나, 우리 강아지.']
      ]
    },
    {
      id: 'fam-gangwon-grandpa', group: 'family', region: 'gangwon', regionName: '강원',
      name: '강원 할아버지', short: '강원 할아버지', emoji: '👴', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-storyteller-1', rate: 0.85, pitch: 0.8, voiceTag: 'beta-accent', voiceChip: '사투리 글자 팩',
      color: '#8A63D2', desc: '허허, 산골 같은 느린 호흡의 강원 할아버지',
      audioUrl: null,
      lines: [
        ['허허, 5분 뒤면 {task} 할 시간이시래요. 책상 좀 정리해 두거라.', '허허, {task} 5분 전이구먼. 천천히 앉아라.'],
        ['자, {task} 시작해 보자. 앉아서 천천히 해도 좋아.', '{task} 할 시간이래요. 앉아서 해 보거라.'],
        ['아직 안 앉았나? 그라면 지금부터라도 얼렁 해야지.', '{task} 아직이구나. 지금 얼렁 앉아라.'],
        ['허허, 다 했구나. 수고했다. 잘했다, 잘했어.', '{task} 끝냈구나. 참 잘했어. 고생 많았다.']
      ]
    },

    /* ── 제주 4 ── */
    {
      id: 'fam-jeju-mom', group: 'family', region: 'jeju', regionName: '제주',
      name: '제주 엄마', short: '제주 엄마', emoji: '👩', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-assistant-3', rate: 0.95, pitch: 1.08, voiceTag: 'beta-accent', voiceChip: '사투리 글자 팩',
      color: '#2B9BB5', desc: '~수다, 혼저 하며 또박또박 잔소리하는 제주 엄마',
      audioUrl: null,
      lines: [
        ['우리 애, 5분 뒤면 {task} 시작수다. 혼저 책상 정리해 놓고 앉아게.', '곧 {task} 할 시간이수다. 5분 남았으니 준비해 놓아게.'],
        ['자, {task} 할 시간이수다. 앉아서 첫 문제부터 해 보게.', '{task} 시작해 보게. 연필 잡고 앉아 있으라.'],
        ['아직 안 했어? 시간 다 됐수다. 지금 당장 앉아게!', '{task} 아직이우다? 혼저 앉아서 해 버리게.'],
        ['아이고, 잘했수다! {task}을 다 해 버렸네. 오늘 참 기특하네.', '우와, {task} 끝냈수다! 우리 애 오늘 최고라우.']
      ]
    },
    {
      id: 'fam-jeju-dad', group: 'family', region: 'jeju', regionName: '제주',
      name: '제주 아빠', short: '제주 아빠', emoji: '👨', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-assistant-5', rate: 0.94, pitch: 0.86, voiceTag: 'beta-accent', voiceChip: '사투리 글자 팩',
      color: '#2B9BB5', desc: '느긋하고 편안한 낮은 목소리의 제주 아빠',
      audioUrl: null,
      lines: [
        ['5분 뒤면 {task} 할 시간이라. 준비해 놓고 앉아.', '5분 남았어. {task} 할 생각하며 앉아 보라.'],
        ['자, {task} 시작해 보자. 앉아서 차근차근 해.', '{task} 시간이라. 연필 잡고 앉아.'],
        ['아직 안 했나? 시간 갔어. 지금 얼른 앉아.', '{task} 아직이면 얼른 앉아서 해라.'],
        ['잘했어. 끝까지 한 거 보기 좋다. 고생 많았어.', '오, {task} 끝냈구나. 잘했어. 이제 한참 쉬어라.']
      ]
    },
    {
      id: 'fam-jeju-grandma', group: 'family', region: 'jeju', regionName: '제주',
      name: '제주 할머니', short: '제주 할머니', emoji: '👵', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-storyteller-9', rate: 0.9, pitch: 1.06, voiceTag: 'beta-accent', voiceChip: '사투리 글자 팩',
      color: '#D45C9A', desc: '할망이 하영 기특해 하는 정겨운 제주 할머니',
      audioUrl: null,
      lines: [
        ['아이고 우리 강아지, 5분 뒤면 {task} 한수다. 물 한 잔 마시고 앉아 두라.', '우리 강아지, 곧 {task} 할 시간이수다. 화장실 다녀오고 앉아.'],
        ['{task} 할 시간이수다. 천천히 해도 되니 앉아서 해 보라.', '자, {task} 시작해 보라. 할망이 옆에 있을게.'],
        ['아직 못 했어? 배는 고프지 않나? 얼른 앉아서 조금이라도 해 보라.', '{task} 아직이우다? 지금이라도 얼른 앉아 보라.'],
        ['아이고, 다 했구나! 할망이 하영 기특하게 보인다. 맛있는 거 먹어라, 얘야.', '어머나, {task} 끝냈구나! 우리 강아지 참 잘했수다.']
      ]
    },
    {
      id: 'fam-jeju-grandpa', group: 'family', region: 'jeju', regionName: '제주',
      name: '제주 할아버지', short: '제주 할아버지', emoji: '👴', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-storyteller-1', rate: 0.85, pitch: 0.8, voiceTag: 'beta-accent', voiceChip: '사투리 글자 팩',
      color: '#8A63D2', desc: '하르방 화법으로 허허 웃는 너그러운 제주 할아버지',
      audioUrl: null,
      lines: [
        ['허허, 5분 뒤면 {task} 할 시간이수다. 책상 정리해 놓고 앉아.', '허허, {task} 5분 전이수다. 천천히 준비해도 좋아.'],
        ['자, {task} 할 시간이수다. 앉아서 천천히 해 보게.', '이제 {task} 시작이수다. 천천히 해도 좋아.'],
        ['아직 안 앉았나? 그라면 지금부터라도 얼른 해야지.', '{task} 아직이우다? 지금 얼른 앉아.'],
        ['허허, 다 했구나. 잘했다, 잘했어. 오늘 수고 많았다.', '{task} 끝냈구나. 고생했수다. 푹 쉬어라.']
      ]
    },
/* ══════════════ ② 외국어 10종 ══════════════ */
    {
      id: 'lang-us', group: 'lang', region: '', regionName: '미국',
      name: '미국 영어', short: '미국 영어', emoji: '🇺🇸', lang: 'en-US', gender: 'f',
      ttsHint: 'en-US-Neural2-F', rate: 1.0, pitch: 1.05, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#3F7BD9', desc: '밝고 친근한 미국식 홈스쿨 엄마, high five!',
      audioUrl: null,
      lines: [
        ["Heads up! {task} starts in five minutes. Grab your pencil!", "Five minutes to {task}, buddy! Get your desk ready."],
        ["Time for {task}! Let's go, buddy—first question, right now.", "It's {task} time! Sit down and let's knock it out together."],
        ["Hey, still not started? Come on, let's do it now.", "Oops, {task} is waiting! Hop back in your chair and start."],
        ["Awesome job finishing {task}! High five!", "You crushed {task}! I'm so proud of you. Fist bump!"]
      ]
    },
    {
      id: 'lang-uk', group: 'lang', region: '', regionName: '영국',
      name: '영국 영어', short: '영국 영어', emoji: '🇬🇧', lang: 'en-GB', gender: 'f',
      ttsHint: 'en-GB-Neural2-A', rate: 0.98, pitch: 1.02, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#5B7BE0', desc: 'Right, chop chop! 점잖고 위트 있는 영국식 mum',
      audioUrl: null,
      lines: [
        ["Right then, {task} starts in five minutes. Off you pop and get ready.", "Five minutes till {task}, lovely. Pencil sharpened and ready?"],
        ["{task} time! Pencil on paper—let's get cracking.", "Right, {task} it is. Sit up straight and let's begin."],
        ["Still not started? Come on, chop chop! Right now, please.", "Tick-tock! {task} won't do itself. Have a go now, please."],
        ["Brilliant! {task} is done. Jolly good work!", "Well done, you finished {task}! That deserves a biscuit, I'd say."]
      ]
    },
    {
      id: 'lang-jp', group: 'lang', region: '', regionName: '일본',
      name: '일본어', short: '일본어', emoji: '🇯🇵', lang: 'ja-JP', gender: 'f',
      ttsHint: 'ja-JP-Neural2-B', rate: 0.98, pitch: 1.05, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#D45C9A', desc: '부드럽고 다정한 일본식 엄마·선생님',
      audioUrl: null,
      lines: [
        ['あと5分で{task}の時間だよ。準備してね。', 'もうすぐ{task}だよ。机の上を片づけて待っててね。'],
        ['さあ、{task}を始めるよ！えんぴつを持って。', '{task}の時間だよ！いっしょにひとつめからやってみよう。'],
        ['まだ始めてないの？今すぐ始めよう！', '{task}がまってるよ。いすにすわって、はじめよう！'],
        ['すごい！{task}ができたね。よくがんばった！', 'やったね、{task}クリア！きょうも でかしたよ！']
      ]
    },
    {
      id: 'lang-cn', group: 'lang', region: '', regionName: '중국',
      name: '중국어', short: '중국어', emoji: '🇨🇳', lang: 'zh-CN', gender: 'f',
      ttsHint: 'cmn-CN-Neural2-A', rate: 1.0, pitch: 1.08, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#D9534F', desc: '밝고 추진력 있는 加油! 중국어 쌤',
      audioUrl: null,
      lines: [
        ['还有五分钟就要开始{task}啦，快去准备！', '注意啦，五分钟后是{task}时间，把桌子整理一下。'],
        ['{task}时间到！拿起笔，马上开始吧！', '来，{task}开始啦！先读第一题，加油！'],
        ['怎么还没开始？现在马上动笔！', '{task}在等你呢，快坐下来开始吧！'],
        ['做得好！{task}完成啦，真棒！', '哇，{task}搞定！给你一个大大的赞！']
      ]
    },
    {
      id: 'lang-es', group: 'lang', region: '', regionName: '스페인',
      name: '스페인어', short: '스페인어', emoji: '🇪🇸', lang: 'es-ES', gender: 'f',
      ttsHint: 'es-ES-Neural2-A', rate: 1.0, pitch: 1.08, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#E8892B', desc: '¡Vamos! 활기차고 정 많은 스페인어 쌤',
      audioUrl: null,
      lines: [
        ['¡Atención! En cinco minutos empieza {task}. ¡Prepara todo!', '¡Quedan cinco minutos para {task}! ¡Ponte listo!'],
        ['¡Ahora empieza {task}! Lápiz en mano, ¡vamos!', '¡Vamos con {task}! Siéntate y lee la primera pregunta.'],
        ['¿Todavía no has empezado? ¡Venga, ahora mismo!', '¡{task} te está esperando! Siéntate y empieza ya.'],
        ['¡Genial! ¡Ya está {task}! ¡Muy bien hecho!', '¡Bravo! Has terminado {task}. ¡Eres una estrella!']
      ]
    },
    {
      id: 'lang-fr', group: 'lang', region: '', regionName: '프랑스',
      name: '프랑스어', short: '프랑스어', emoji: '🇫🇷', lang: 'fr-FR', gender: 'f',
      ttsHint: 'fr-FR-Neural2-A', rate: 0.98, pitch: 1.05, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#5B7BE0', desc: 'Allez, on y va! 단정하고 우아한 프랑스어 쌤',
      audioUrl: null,
      lines: [
        ["Attention, c'est {task} dans cinq minutes. Prépare-toi !", "Plus que cinq minutes avant {task} ! File te préparer."],
        ["C'est parti pour {task} ! Prends ton crayon et on y va.", "Allez, on commence : {task} ! Assieds-toi, on y va."],
        ["Toujours pas commencé ? Allez, on s'y met maintenant !", "On s'y met : {task} ! Assieds-toi maintenant."],
        ["Bravo ! Tu as fini : {task} ! Très bien travaillé !", "Super ! {task}, c'est fait ! Tu peux être fier de toi."]
      ]
    },
    {
      id: 'lang-de', group: 'lang', region: '', regionName: '독일',
      name: '독일어', short: '독일어', emoji: '🇩🇪', lang: 'de-DE', gender: 'f',
      ttsHint: 'de-DE-Neural2-A', rate: 0.98, pitch: 1.0, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#3E9C74', desc: 'Los geht\'s! 또박또박 단호하지만 다정한 독일어 쌤',
      audioUrl: null,
      lines: [
        ["Achtung! In fünf Minuten ist {task} dran. Mach dich bereit.", "Noch fünf Minuten bis {task}! Richte deinen Platz her."],
        ["Los geht's! Jetzt ist {task} dran. Stift in die Hand!", "Auf geht's: {task}! Setz dich hin und fang an."],
        ["Noch nicht angefangen? Na, dann aber fix, jetzt!", "Hey, {task} ist dran! Setz dich hin und leg los."],
        ["Super gemacht! {task} geschafft! Weiter so!", "Klasse! Du hast {task} geschafft. Ich bin stolz auf dich!"]
      ]
    },
    {
      id: 'lang-ru', group: 'lang', region: '', regionName: '러시아',
      name: '러시아어', short: '러시아어', emoji: '🇷🇺', lang: 'ru-RU', gender: 'f',
      ttsHint: 'ru-RU-Neural2-A', rate: 0.98, pitch: 1.02, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#B8431B', desc: 'Молодец! 힘 있고 열정적인 러시아어 쌤',
      audioUrl: null,
      lines: [
        ['Внимание! Через пять минут начинаем {task}. Приготовься!', 'Осталось пять минут! Скоро {task}. Всё готово?'],
        ['{task} начинаем! Бери ручку и вперёд!', 'Пора {task}! Садись и начинай с первого задания.'],
        ['Всё ещё не начал? Давай, сейчас же!', 'Ну что, ещё не начал? Садись, {task}!'],
        ['Молодец! {task} — ты справился! Отличная работа!', 'Ура! Ты закончил. {task} — готово! Ты сегодня герой!']
      ]
    },
    {
      id: 'lang-it', group: 'lang', region: '', regionName: '이탈리아',
      name: '이탈리아어', short: '이탈리아어', emoji: '🇮🇹', lang: 'it-IT', gender: 'f',
      ttsHint: 'it-IT-Neural2-A', rate: 1.0, pitch: 1.08, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#2E9E63', desc: 'Forza! 손짓이 느껴지는 활기찬 이탈리아어 쌤',
      audioUrl: null,
      lines: [
        ['Attenzione! Tra cinque minuti: {task}. Preparati!', 'Mancano cinque minuti: {task}! Sei pronto?'],
        ['Vai, si comincia: {task}! Matita in mano!', 'Forza, cominciamo: {task}! Siediti e leggi la prima domanda.'],
        ['Ancora niente? Dai, si comincia adesso!', 'Ehi, si comincia: {task}! Siediti e inizia subito.'],
        ['Bravissimo! {task}: fatto! Ottimo lavoro!', 'Evviva! Hai finito: {task}! Sei una forza!']
      ]
    },
    {
      id: 'lang-vi', group: 'lang', region: '', regionName: '베트남',
      name: '베트남어', short: '베트남어', emoji: '🇻🇳', lang: 'vi-VN', gender: 'f',
      ttsHint: 'vi-VN-Neural2-A', rate: 1.0, pitch: 1.05, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#DF9A22', desc: 'Cố lên! 따뜻하고 또렷한 베트남어 쌤',
      audioUrl: null,
      lines: [
        ['Chú ý nhé, còn năm phút nữa là vào {task} đấy. Chuẩn bị đi!', 'Còn năm phút là {task} rồi! Con chuẩn bị bàn học đi nhé.'],
        ['Đến giờ {task} rồi! Cầm bút lên nào, bắt đầu thôi!', 'Nào mình cùng {task} thôi! Ngồi xuống, làm câu đầu tiên nhé.'],
        ['Chưa bắt đầu à? Nhanh lên, làm ngay đi!', 'Này, {task} đang đợi kìa! Ngồi xuống và bắt đầu ngay nào.'],
        ['Giỏi lắm! {task} xong rồi. Tuyệt vời!', 'Hoan hô! Con làm xong {task} rồi! Giỏi quá đi!']
      ]
    },
/* ══════════════ ③ 캐릭터·상황 16종 (남/여 8쌍) ══════════════ */
    {
      id: 'char-teacher-warm-f', group: 'character', region: '', regionName: '담임 쌤',
      name: '다정한 담임 쌤 (여)', short: '다정한 담임 쌤 ♀', emoji: '👩‍🏫', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-assistant-3', rate: 0.95, pitch: 1.05, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#3E9C74', desc: '밝고 다정한 여자 담임 선생님, 하이파이브!',
      audioUrl: null,
      lines: [
        ['우리 친구, 5분 뒤면 {task} 시간이에요. 책상 위에 필요한 것만 꺼내 둘까요?', '5분 있으면 {task}을 시작해요. 물 한 모금 마시고 마음의 준비 해 볼까요?'],
        ['{task} 시작해요. 첫 문제 하나만 같이 읽어 볼까요? 준비됐죠?', '자, {task} 시간이에요. 오늘도 천천히, 하나씩 해 보면 돼요.'],
        ['조금 늦어졌네요. 괜찮아요, 지금 첫 문제부터 다시 시작해 봐요.', '아직 {task} 전이네요? 선생님이 옆에 있을게요. 지금 앉아 볼까요?'],
        ['와, {task} 완성! 끝까지 해낸 우리 친구 정말 멋져요. 하이파이브!', '멋지게 {task} 끝냈어요! 스스로 해냈으니 오늘 하루가 반짝반짝해요.']
      ]
    },
    {
      id: 'char-teacher-warm-m', group: 'character', region: '', regionName: '담임 쌤',
      name: '다정한 담임 쌤 (남)', short: '다정한 담임 쌤 ♂', emoji: '👨‍🏫', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-assistant-5', rate: 0.95, pitch: 0.92, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#4E7BD9', desc: '차분하고 따뜻한 남자 담임 선생님',
      audioUrl: null,
      lines: [
        ['자, 친구들. 5분 뒤면 {task} 시간이에요. 미리 준비해 둘까요?', '5분 후에 {task}을 시작해요. 책상 정리하고 앉아 있을까요?'],
        ['{task} 시작해요. 첫 번째 것부터 천천히 해 보면 돼요.', '이제 {task} 시간이에요. 연필 들고 차분히 시작해 볼까요?'],
        ['아직 안 됐구나. 괜찮아요, 지금이라도 앉아서 시작해 봐요.', '조금 늦었지만 괜찮아요. {task}, 지금 한 문제부터 해 봐요.'],
        ['멋지게 해냈어요! {task} 완료. 오늘 정말 수고 많았어요.', '{task} 끝! 끝까지 해낸 친구, 정말 자랑스러워요.']
      ]
    },
    {
      id: 'char-tiger-f', group: 'character', region: '', regionName: '호랑이 쌤',
      name: '호랑이 쌤 (여)', short: '호랑이 쌤 ♀', emoji: '🐯', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-podcaster-4', rate: 1.1, pitch: 1.12, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#E8892B', desc: '호통치다가 금방 웃어 주는 유쾌한 여자 호랑이 쌤',
      audioUrl: null,
      lines: [
        ['잠깐! 5분 뒤면 {task} 시작이야. 호랑이 쌤이 지켜보고 있다?', '5분 뒤 {task} 한다! 준비 안 하면 호랑이 쌤이 안다, 으르렁?'],
        ['어이, 거기! {task} 시간이다! 3초 안에 앉아서 첫 문제 읽어!', '{task} 시작! 연필 잡고 첫 문제부터 차례대로 간다!'],
        ['아직 안 했지? 호랑이 쌤 눈에 다 보인다! 지금 당장 시작!', '{task} 아직이야? 으르렁! 지금 앉아서 해야 호랑이도 웃는다.'],
        ['오~ 해냈구나! 호랑이 쌤도 인정! 오늘 진짜 멋졌어! 하하!', '해냈다, {task}! 호랑이 쌤 도장 쾅! 오늘 최고야!']
      ]
    },
    {
      id: 'char-tiger-m', group: 'character', region: '', regionName: '호랑이 쌤',
      name: '호랑이 쌤 (남)', short: '호랑이 쌤 ♂', emoji: '🐯', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-podcaster-9', rate: 1.08, pitch: 0.82, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#D9534F', desc: '짧고 힘 있는 명령조, 그래도 웃음이 섞인 남자 호랑이 쌤',
      audioUrl: null,
      lines: [
        ['어이, 거기! 5분 뒤면 {task} 시간이다. 준비해!', '5분 뒤 {task} 시작이다. 호랑이 쌤이 지켜보고 있다.'],
        ['{task} 시작! 3초 안에 연필 잡고 첫 문제 읽는다!', '어이, {task} 시간이다! 앉아서 바로 시작!'],
        ['아직이야? 호랑이처럼 으르렁하기 전에 지금 당장 앉아!', '{task} 아직이지? 셋까지 센다! 하나, 둘, 지금 앉아!'],
        ['잘했어! 호랑이 쌤이 보증한다. 오늘 {task} 완벽했어!', '오~ {task} 끝냈구나! 호랑이 쌤도 박수 친다, 짝짝짝!']
      ]
    },
    {
      id: 'char-coach-f', group: 'character', region: '', regionName: '열혈 코치',
      name: '열혈 코치 (여)', short: '열혈 코치 ♀', emoji: '📣', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-podcaster-4', rate: 1.15, pitch: 1.2, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#E8892B', desc: '선수! 출발! 에너지 넘치는 여자 체육 코치',
      audioUrl: null,
      lines: [
        ['자, 선수! 5분 뒤 {task} 스타트! 몸 풀고 호흡 한번 가자!', '선수, 5분 남았다! {task} 준비 완료? 호흡 가다듬자!'],
        ['출발! {task} 시작! 첫 문제 돌파! 할 수 있어, 가자고!', '가자, 선수! {task} 스타트! 오늘도 최선을 다해!'],
        ['집중! 아직 안 뛰었지? 지금 바로 코트로! 다시 시작!', '선수, 아직이야? {task} 기다린다! 지금 바로 달려!'],
        ['끝! 완주했어! {task} 클리어! 오늘 최고 기록 갱신이야!', '나이스! {task} 완주! 선수, 오늘 정말 멋진 경기였어!']
      ]
    },
    {
      id: 'char-coach-m', group: 'character', region: '', regionName: '열혈 코치',
      name: '열혈 코치 (남)', short: '열혈 코치 ♂', emoji: '📣', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-podcaster-9', rate: 1.1, pitch: 0.86, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#3F7BD9', desc: '우렁찬 호령체, 힘 넘치는 남자 체육 코치',
      audioUrl: null,
      lines: [
        ['선수! 5분 뒤면 {task} 달린다! 준비 완료됐나?', '5분 남았다, 선수! {task} 준비하고 호흡 가다듬어!'],
        ['{task}, 출발! 첫 문제부터 돌진! 가자!', '가자, 선수! {task} 시작! 오늘도 힘차게 달려!'],
        ['아직 안 달렸어? 지금이 승부처야! 바로 시작!', '선수! {task} 아직이지? 지금 당장 출발!'],
        ['수고했어, 선수! {task} 완주! 오늘 진짜 멋진 경기였어!', '좋았어! {task} 골인! 오늘 훈련 최고였어!']
      ]
    },
    {
      id: 'char-sibling-f', group: 'character', region: '', regionName: '언니·누나',
      name: '언니·누나', short: '언니·누나', emoji: '🥰', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-assistant-3', rate: 1.05, pitch: 1.16, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#D45C9A', desc: '살짝 시크하지만 잘 챙겨 주는 언니·누나',
      audioUrl: null,
      lines: [
        ['야, 5분 뒤에 {task} 시작이야. 얼른 책상 정리부터 해.', '5분 남았어. {task} 할 거니까 공책부터 펴 놔.'],
        ['{task} 시간이야! 앉아서 첫 문제 풀어 봐, 내가 봐줄게.', '자, {task} 시작! 오늘은 좀 빠르게 해 볼까?'],
        ['아직 안 했지? 핸드폰 그만 보고 얼른 앉아.', '{task} 아직이야? 빨리 앉아, 이따 뭐 해 줄게.'],
        ['오~ 다 했네! 우리 동생 짱이다. 이따 뭐 해 줄게?', '우와, {task} 끝냈네! 역시 내 동생. 하이파이브!']
      ]
    },
    {
      id: 'char-sibling-m', group: 'character', region: '', regionName: '오빠·형',
      name: '오빠·형', short: '오빠·형', emoji: '😎', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-podcaster-9', rate: 1.05, pitch: 0.86, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#5B7BE0', desc: '툭툭 던지듯 재촉하지만 끝엔 인정해 주는 오빠·형',
      audioUrl: null,
      lines: [
        ['야, 5분 뒤 {task} 한다. 얼른 준비해.', '5분 남았다. {task} 할 준비해 놔.'],
        ['{task} 시작하자. 앉아서 한 문제부터 풀어 봐.', '자, {task} 시간이야. 빠르게 앉아.'],
        ['아직이네? 빨리 해, 나 졸려서 기다려야 하잖아.', '{task} 아직? 빨리 안 하면 내가 먼저 해 버린다?'],
        ['오~ 진짜 다 했네? 인정. 오늘 고생했어.', '{task} 끝냈구나! 내 동생 제법인데? 하이파이브.']
      ]
    },
    {
      id: 'char-friend-f', group: 'character', region: '', regionName: '또래 친구',
      name: '또래 친구 (여)', short: '또래 친구 ♀', emoji: '👧', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-assistant-3', rate: 1.1, pitch: 1.4, voiceTag: 'beta-accent', voiceChip: '캐릭터 말투',
      color: '#E6A317', desc: '같이 하자! 들뜬 여자아이 말투',
      audioUrl: null,
      lines: [
        ['야, 5분 뒤에 {task} 한대! 같이 준비하자!', '어? 5분 뒤에 {task} 시작이래! 나도 같이 할게!'],
        ['{task} 시작이야! 나도 지금 할게, 같이 가자!', '자, {task} 시작! 우리 같이 하면 빨리 끝나!'],
        ['어? 아직 안 했어? 빨리 해! 같이 하기로 했잖아!', '{task} 아직이야? 어서 앉자, 나도 기다리고 있어!'],
        ['우와, {task} 다 했네! 우리 최고다! 진짜 멋져!', '야, {task} 끝냈어? 대박! 같이 박수 치자, 짝짝짝!']
      ]
    },
    {
      id: 'char-friend-m', group: 'character', region: '', regionName: '또래 친구',
      name: '또래 친구 (남)', short: '또래 친구 ♂', emoji: '👦', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-podcaster-9', rate: 1.08, pitch: 1.25, voiceTag: 'beta-accent', voiceChip: '캐릭터 말투',
      color: '#3E9C74', desc: '씩씩하고 장난기 있는 남자아이 말투',
      audioUrl: null,
      lines: [
        ['5분 뒤 {task} 시작이래. 준비됐어?', '5분 뒤에 {task} 한대! 나도 같이 할게!'],
        ['{task} 시작! 첫 문제부터 가자고!', '자, {task} 시작! 나는 벌써 문제 펴 놨어!'],
        ['아직 안 해? 나는 다 했는데. 빨리 해!', '{task} 아직이야? 어서 앉아, 같이 하자!'],
        ['오, 끝냈다! {task} 클리어! 다음 거 가자!', '야, {task} 끝냈어? 멋지다! 하이파이브!']
      ]
    },
    {
      id: 'char-queen', group: 'character', region: '', regionName: '사극 중전',
      name: '사극 중전', short: '사극 중전', emoji: '👑', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-storyteller-9', rate: 0.88, pitch: 0.95, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#B8862B', desc: '위엄 있고 우아한 오리지널 궁중체 중전마마',
      audioUrl: null,
      lines: [
        ['5분 뒤면 {task} 할 시각이니, 마음의 옷깃을 여미고 준비하라.', '5분이 남았도다. {task} 앞두고 마음을 가다듬어라.'],
        ['이제 {task}할 시각이로다. 앉아 첫 획부터 차근히 이어 가거라.', '{task}할 때가 되었도다. 상 위를 정돈하고 앉으라.'],
        ['아직 뜻을 펴지 않았도다. 지금 당장 마음을 가다듬고 시작하라.', '{task}를 아직 미루고 있느냐. 지금이라도 앉아 시작하라.'],
        ['참으로 기특하도다. {task}을 마쳤으니, 본궁이 칭찬을 내리노라.', '{task}을 해내었구나. 오늘의 공은 참으로 곱도다. 수고하였다.']
      ]
    },
    {
      id: 'char-king', group: 'character', region: '', regionName: '사극 임금님',
      name: '사극 임금님', short: '사극 임금님', emoji: '👑', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-storyteller-1', rate: 0.84, pitch: 0.64, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#B8431B', desc: '과인, 하명하노니 — 위엄 있는 오리지널 왕명체',
      audioUrl: null,
      lines: [
        ['5분 뒤면 {task} 할 시각이로다. 과인이 미리 알리노니 준비하라.', '5분 뒤 {task}를 시작하노라. 마음을 다잡고 기다리라.'],
        ['{task}할 시각이로다! 어서 앉아 첫 문제를 펼치라.', '지금 {task}할 때로다. 연필을 들어 시작하라.'],
        ['아직 시작하지 않았는가! 지금 당장 앉아 과인의 명을 따르라.', '{task}를 아직 펼치지 않았구나. 지금 당장 시작하라.'],
        ['잘하였도다. {task}을 마쳤으니 과인이 크게 칭찬하노라.', '{task}을 해 내었도다. 과인이 인정하노니 참으로 기특하구나.']
      ]
    },
    {
      id: 'char-news-f', group: 'character', region: '', regionName: '뉴스 아나운서',
      name: '뉴스 아나운서 (여)', short: '뉴스 아나운서 ♀', emoji: '📺', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-assistant-3', rate: 1.0, pitch: 1.04, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#3F7BD9', desc: '또렷하고 신뢰감 있는 여자 보도체',
      audioUrl: null,
      lines: [
        ['잠시 후 5분 뒤, {task} 시간이 시작됩니다. 준비해 주시기 바랍니다.', '5분 뒤 {task} 소식이 시작됩니다. 미리 준비해 주시기 바랍니다.'],
        ['지금부터 {task} 시간입니다. 앉아서 첫 문제부터 시작하시죠.', '{task}, 지금 시작합니다. 책상에 앉아 첫 문제를 펼쳐 주시기 바랍니다.'],
        ['아직 시작되지 않았습니다. 지금 바로 시작해 주십시오.', '{task} 시간이 지나고 있습니다. 지금 앉아서 시작해 주시기 바랍니다.'],
        ['방금 {task} 완료되었습니다. 오늘도 수고 많으셨습니다.', '{task}, 무사히 끝났습니다. 오늘의 집중력, 아주 훌륭했습니다.']
      ]
    },
    {
      id: 'char-news-m', group: 'character', region: '', regionName: '뉴스 아나운서',
      name: '뉴스 아나운서 (남)', short: '뉴스 아나운서 ♂', emoji: '📺', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-assistant-5', rate: 0.98, pitch: 0.86, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#2B9BB5', desc: '차분한 낮은 바리톤, 또박또박한 남자 보도체',
      audioUrl: null,
      lines: [
        ['5분 뒤 {task} 시간이 시작됩니다. 차분히 준비하시기 바랍니다.', '5분 후, {task} 소식을 전해 드립니다. 미리 준비해 주시기 바랍니다.'],
        ['{task} 시간입니다. 자리에 앉아 첫 문제를 시작해 보시죠.', '지금부터 {task}를 시작합니다. 책상에 앉아 주시기 바랍니다.'],
        ['아직 시작 전입니다. 지금 바로 시작해 주시기 바랍니다.', '{task}가 조금 늦어지고 있습니다. 지금 앉아 시작해 주시기 바랍니다.'],
        ['{task}, 성공적으로 마쳤습니다! 오늘 하루도 잘 보내고 계십니다.', '{task} 완료 소식입니다. 오늘 집중한 시간, 참 훌륭했습니다.']
      ]
    },
    {
      id: 'char-secretary-f', group: 'character', region: '', regionName: '친절한 비서',
      name: '친절한 비서 (여)', short: '친절한 비서 ♀', emoji: '🎀', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-assistant-3', rate: 0.98, pitch: 1.04, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#D45C9A', desc: '작은 주인님, 일정 안내드립니다 — 정중한 여자 비서',
      audioUrl: null,
      lines: [
        ['작은 주인님, 5분 뒤 {task} 일정이 있습니다. 미리 준비해 두시겠어요?', '작은 주인님, {task} 일정까지 5분 남았습니다. 공책을 펴 둘까요?'],
        ['지금 {task} 시간입니다. 앉아서 첫 번째 항목부터 시작하시겠어요?', '{task} 일정을 시작해 드릴게요. 연필 들고 앉아 주세요.'],
        ['일정이 지연되고 있습니다. 지금 바로 시작하시는 것을 추천드려요.', '{task} 일정이 대기 중입니다. 지금 앉아 시작하시죠.'],
        ['완료 확인했습니다, {task} 끝! 정말 수고 많으셨어요. 다음 일정도 도와드릴게요.', '{task} 완료! 작은 주인님 오늘도 멋지게 해내셨어요. 칭찬 배지를 드리고 싶어요.']
      ]
    },
    {
      id: 'char-secretary-m', group: 'character', region: '', regionName: '친절한 비서',
      name: '친절한 비서 (남)', short: '친절한 비서 ♂', emoji: '🎀', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-assistant-5', rate: 0.96, pitch: 0.9, voiceTag: 'natural', voiceChip: '자연 목소리',
      color: '#5B7BE0', desc: '주인님, 안내드립니다 — 차분하고 정중한 남자 비서',
      audioUrl: null,
      lines: [
        ['주인님, 5분 뒤 {task} 일정이 잡혀 있습니다. 준비해 두시겠어요?', '주인님, {task} 일정까지 5분 남았습니다. 책상을 정리해 둘까요?'],
        ['{task} 시간이 되었습니다. 자리에 앉아 첫 항목부터 시작하시죠.', '{task} 일정을 시작하겠습니다. 연필을 들어 주시겠어요?'],
        ['아직 시작 전이십니다. 지금 바로 시작하시는 걸 추천드립니다.', '{task} 일정이 지연되고 있습니다. 지금 앉아 시작하시죠.'],
        ['모두 완료되었습니다. {task} 클리어! 수고하셨어요, 다음 일정도 준비해 둘게요.', '{task} 완료되었습니다. 주인님 오늘 집중력이 아주 훌륭하십니다.']
      ]
    },

    /* ══════════════ ④ 보너스 · 막내 동생 2종 ══════════════ */
    {
      id: 'char-little-sister', group: 'little', region: '', regionName: '막내 여동생',
      name: '막내 여동생', short: '막내 여동생', emoji: '🍼', lang: 'ko-KR', gender: 'f',
      ttsHint: 'ko-kr-assistant-3', rate: 1.08, pitch: 1.55, voiceTag: 'beta-accent', voiceChip: '캐릭터 말투',
      color: '#D45C9A', desc: '흥! 엄마한테 일러버릴 거야 — 귀여운 아기 앙탈 혼내기',
      audioUrl: null,
      lines: [
        ['어? 5분 뒤에 {task} 한다며? 나도 앉을 거야! 같이 하자, 응?', '5분 있으면 {task} 한대! 나는 벌써 앉을 준비 끝냈어, 히히.'],
        ['빨리빨리! {task} 시작이야! 나는 벌써 앉았는데~', '{task} 시간이야! 엄마 닮아서 말 잘 듣지, 나는!'],
        ['흥! 아직도 안 해? 엄마한테 일러버릴 거야! 지금 당장 앉아!', '에이~ {task} 아직이야? 나는 다 했는데! 빨리빨리, 흥!'],
        ['히히, {task} 다 했네! 나보다 잘했어~ 칭찬해 줄게, 쪽!', '와~ {task} 끝났다! 우리 집 최고야! 짝짝짝! 히히']
      ]
    },
    {
      id: 'char-little-brother', group: 'little', region: '', regionName: '막내 남동생',
      name: '막내 남동생', short: '막내 남동생', emoji: '🍼', lang: 'ko-KR', gender: 'm',
      ttsHint: 'ko-kr-assistant-5', rate: 1.08, pitch: 1.45, voiceTag: 'beta-accent', voiceChip: '캐릭터 말투',
      color: '#3F7BD9', desc: '빨리빨리! 나는 벌써 했거든? 씩씩한 아기 남동생',
      audioUrl: null,
      lines: [
        ['어이, 5분 뒤면 {task} 한대! 나도 같이 할래, 응?', '5분 뒤에 {task} 한다며? 나는 벌써 준비했거든?'],
        ['{task} 시간이다! 빨리 앉아! 나는 벌써 준비했거든?', '빨리빨리! {task} 시작이야! 나도 옆에 앉을 거야!'],
        ['에이, 아직 안 했어? 엄마한테 말할 거야! 빨리빨리 앉아!', '흥, {task} 아직이야? 나는 벌써 끝냈는데! 어서 앉아!'],
        ['우와, 다 했네! 진짜 멋있다! 내가 박수 쳐 줄게, 짝짝짝!', '히히, {task} 끝났다! 최고최고! 하이파이브!']
      ]
    },

  ];
  var MAP = {};
  PACKS.forEach(function (p) { MAP[p.id] = p; });

  var STAGE_KEYS = ['before', 'start', 'late', 'done'];
  var STAGE_LABELS = ['시작 5분 전 · 예고', '정각 · 출동', '미완료·지연 · 재알림', '완료 체크 · 칭찬·보상'];

  function get(id) { return MAP[id] || null; }

  function groupName(gid) {
    for (var i = 0; i < GROUPS.length; i++) if (GROUPS[i].id === gid) return GROUPS[i].name;
    return '';
  }

  function countOf(gid) {
    if (gid === 'all') return PACKS.length;
    var n = 0;
    for (var i = 0; i < PACKS.length; i++) if (PACKS[i].group === gid) n++;
    return n;
  }

  /* {task} · {할일} · {label} 치환
     · 국내 팩: task = 그때의 할 일(블록 이름), label = 상황 이름
     · 외국어 팩: task = 그 언어의 상황 낱말 (LANG_TASK_WORDS), 없으면 들어온 task 그대로 */
  function subst(pack, raw, ctx) {
    ctx = ctx || {};
    var task = ctx.task != null && ctx.task !== '' ? String(ctx.task) : '공부';
    var cid = ctx.catId || '';
    if (pack && pack.group === 'lang' && cid) {
      var w = LANG_TASK_WORDS[pack.lang];
      if (w && w[cid]) task = w[cid];
    }
    var label = ctx.label != null && ctx.label !== '' ? String(ctx.label) : task;
    return String(raw == null ? '' : raw)
      .replace(/\{task\}/g, task)
      .replace(/\{할일\}/g, task)
      .replace(/\{label\}/g, label);
  }

  function hashStr(s) {
    var h = 0; s = String(s == null ? '' : s);
    for (var i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0;
    return h;
  }

  /* 팩의 단계별 대사 한 줄을 돌려준다.
     seed 를 주면 그 값에 따라 2문장(변형) 중 하나를 고른다(같은 seed → 같은 문장).
     seed 없이 부르면 첫 번째 문장(대표 문장, 미리보기용). */
  function line(pack, stageIdx, ctx, seed) {
    if (!pack || !pack.lines) return '';
    var idx = Math.max(0, Math.min(3, stageIdx | 0));
    var arr = pack.lines[idx] || [];
    if (!arr.length) return '';
    var raw = arr[0];
    if (seed != null && arr.length > 1) raw = arr[hashStr(seed) % arr.length];
    return subst(pack, raw, ctx);
  }

  /* 첫 번째 문장(raw) 그대로 (시트 4단계 미리보기용 — 치환은 subst 로) */
  function rawLines(pack, ctx) {
    var out = [];
    for (var i = 0; i < 4; i++) out.push(line(pack, i, ctx, null));
    return out;
  }

  window.HB_VOICE_PACKS = {
    VERSION: 1,
    UPDATED: '2026-12-23',
    GROUPS: GROUPS,
    PACKS: PACKS,
    MAP: MAP,
    STAGE_KEYS: STAGE_KEYS,
    STAGE_LABELS: STAGE_LABELS,
    LANG_TASK_WORDS: LANG_TASK_WORDS,
    get: get,
    groupName: groupName,
    countOf: countOf,
    subst: subst,
    line: line,
    rawLines: rawLines
  };

})();
