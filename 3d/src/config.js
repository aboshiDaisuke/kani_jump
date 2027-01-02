// ゲームの決めごとを 1 か所に集めた表。ここにはロジックも three.js も書かない。
//
// 座標: 1 単位 = 1 m。x は右が +、y は上が +。みくちゃんは常に z = 0 にいて、
// 前方は -z。走った距離 dist に対して、道のり d にある物は z = dist - d に見える。

export const LANES = [-2.4, 0, 2.4];

export const PHYSICS = {
  gravity: 36,
  jumpVelocity: 13.6, // 滞空 約 0.76 秒 / 最高 約 2.6 m
  doubleJumpVelocity: 11.5, // 空中でもう 1 回。だれでも 1 回、「げんき」は 2 回
  bounceVelocity: 15.5, // 踏みつけたときの跳ね返り
  bagVelocity: 17, // ゴミぶくろを踏んだときの跳ね返り (高い けいとだまに とどく)
  fastFallVelocity: -24, // 空中で下を押したときの急降下
  glideFallSpeed: 3.2, // ふわふわ滑空の落下速度の上限
  laneSpeed: 24,
  slideTime: 0.62,
  inputBuffer: 0.16, // 着地直前の入力を覚えておく秒数
  landSoon: 0.11, // 着地まで この秒数を切っていたら、空中ではとばず、着地と同時に とびなおす
  coyote: 0.08, // ぶつかった瞬間から、この秒数のあいだは操作がまだ間に合う
};

/**
 * 難しさ。3 つのあいだで違う数字は、ぜんぶここに置く (ルールの側に「かんたんなら」と書かない)。
 * ふつう のコースは、同じ種なら いつも同じになる (test で見張っている)。
 */
export const DIFFICULTIES = [
  {
    id: 'easy', name: 'かんたん', text: 'ゆっくり。はじめての 人に',
    startSpeed: 9, maxSpeed: 17, speedPerMeter: 0.003,
    tempo: [1.4, 1.2], // 部品の拍の長さ (走りはじめ → ramp m 先)。1 より大きいと ゆったり並ぶ
    gap: [1.5, 0.95], // 部品と部品のあいだの秒数 (走りはじめ → ramp m 先)
    ramp: 2600,
    streak: 3, // 障害物の部品が、これだけつづいたら ひとやすみ
    tiers: ['easy'], // 部品表のどの段を見るか。書いていない部品は出ない
    tierStart: [0, 480, 1000], // その段の部品が出はじめる距離
    tierWeight: [1, 0.85, 0.7], // いまの段より何段やさしいか → 出やすさ
    approach: 0.6, // 迫ってくる物の速さ (OBSTACLES の approach の何倍か)
    charms: 2, // はじめから もっている おまもりの数
    gift: { kind: 'bubble', time: 40 }, // 走りはじめと、つぎの世界に入るたびにもらえる物
  },
  {
    id: 'normal', name: 'ふつう', text: 'ちょうどいい はやさ',
    startSpeed: 12, maxSpeed: 30, speedPerMeter: 0.006, // 3000 m で最高速
    tempo: [1.18, 0.92], gap: [1.05, 0.62], ramp: 2600, streak: 4,
    tiers: ['tier'], tierStart: [0, 220, 600, 1150, 1900], tierWeight: [1, 0.75, 0.4, 0.2, 0.12],
    approach: 1, gift: null, charms: 1,
  },
  {
    id: 'hard', name: 'むずかしい', text: 'はやい！ じしんが ある 人に',
    startSpeed: 16, maxSpeed: 36, speedPerMeter: 0.009,
    tempo: [1.04, 0.92], gap: [0.84, 0.5], ramp: 1800, streak: 5,
    tiers: ['hard', 'tier'], tierStart: [0, 0, 0, 150, 600], tierWeight: [1, 0.9, 0.45, 0.12, 0.06],
    approach: 1, gift: null, charms: 0,
  },
];

// 見た目より少し小さい当たり判定 (遊びやすさ優先)
export const PLAYER = { halfX: 0.55, halfZ: 0.4, height: 1.1, slideHeight: 0.6 };

/** みくちゃんの 3 色。能力は 1 つだけ */
export const COLORS = [
  { id: 'pink', name: 'ピンク', ability: 'glide', abilityName: 'ふわふわ', abilityText: 'ながおしで ふわふわ' },
  { id: 'yellow', name: 'きいろ', ability: 'rich', abilityName: 'キラキラ', abilityText: '貝がらが 1.5ばい' },
  { id: 'red', name: 'あか', ability: 'tripleJump', abilityName: 'げんき', abilityText: '3かい ジャンプ！' },
];

/** 着せかえ (price は貝がらの枚数。0 は最初から持っている) */
export const HATS = [
  { id: 'none', name: 'なし', price: 0 },
  { id: 'ribbon', name: 'リボン', price: 150 },
  { id: 'straw', name: 'むぎわらぼうし', price: 300 },
  { id: 'party', name: 'パーティーぼうし', price: 500 },
  { id: 'headphones', name: 'ヘッドホン', price: 800 },
  { id: 'santa', name: 'サンタぼうし', price: 1200 },
  { id: 'crown', name: 'おうかん', price: 2500 },
];

/** 世界。WORLD_LENGTH m ごとに順番に切り替わり、最後まで行ったら最初に戻る */
export const WORLD_LENGTH = 450;
/** guest: 近づいたときだけ読む世界 (world.js の need)。ほかは、はじめに読んでおく */
export const WORLDS = [
  { id: 'gotanda', name: 'とうきょう ごたんだ' },
  { id: 'town', name: 'にぎやかタウン' },
  { id: 'kyoto', name: 'もみじの きょうと', guest: true },
  { id: 'festival', name: 'よるの おまつり' },
  { id: 'snow', name: 'ゆきの くに' },
  { id: 'paris', name: 'ゆうぐれの パリ', guest: true },
  { id: 'newyork', name: 'よるの ニューヨーク', guest: true },
  { id: 'cyber', name: 'サイバー くうかん', guest: true },
  { id: 'beach', name: 'なみうちビーチ' },
];
export const CORE_WORLDS = WORLDS.filter((w) => !w.guest);

/**
 * 障害物の種類。見た目 (skin) は世界ごとに違うが、大きさと避け方は同じ。
 * bottom〜top: 当たる高さの範囲。halfX / halfZ: 当たる幅・奥行きの半分。
 * approach: 道の流れに加えて手前へ迫ってくる速さ (m/s)。
 * stomp: 上から踏むと跳ねて倒せる。
 * flock だけは空中にいて、跳ばなければ当たらない ('stay')。
 */
export const OBSTACLES = {
  low: { halfX: 0.95, halfZ: 0.4, bottom: 0, top: 0.95, approach: 0, stomp: false, avoid: ['jump', 'dodge'] },
  bar: { halfX: 1.1, halfZ: 0.25, bottom: 0.85, top: 3.4, approach: 0, stomp: false, avoid: ['slide', 'dodge'] },
  wall: { halfX: 1.0, halfZ: 1.6, bottom: 0, top: 3.6, approach: 0, stomp: false, avoid: ['dodge'] },
  mover: { halfX: 0.85, halfZ: 0.95, bottom: 0, top: 1.35, approach: 7, stomp: false, avoid: ['jump', 'dodge'] },
  critter: { halfX: 0.6, halfZ: 0.5, bottom: 0, top: 0.8, approach: 0, stomp: true, avoid: ['jump', 'stomp', 'dodge'] },
  flock: { halfX: 1.0, halfZ: 0.7, bottom: 1.6, top: 4.2, approach: 4, stomp: false, avoid: ['stay', 'slide', 'dodge'] },
};

/** はじめて出会う障害物の上に出す、ひとこと */
export const HINTS = {
  low: 'ジャンプ！',
  bar: 'しゃがんで！',
  wall: 'よけて！',
  mover: 'くるよ！ ジャンプ！',
  critter: 'ふんでみて！',
  bag: 'ふんで！',
  flock: 'とばないで！',
};

/** 世界ごとの見た目の割り当て (world.js の createObstacle が使う) */
export const SKINS = {
  gotanda: { low: '駅の自動改札', bar: '道の案内板', wall: 'とまっているバス', mover: '走ってくるタクシー', critter: 'スーツねこ', flock: 'カラスの群れ' },
  beach: { low: '砂のおしろ', bar: '流木のゲートと貝の旗', wall: 'ひっくり返った大きなボート', mover: 'ころがるビーチボール', critter: 'ヤドカリ', flock: 'カモメの群れ' },
  town: { low: '工事のバリケード', bar: '踏切のしましまバー', wall: 'とまっているトラック', mover: '走ってくる車', critter: 'おそうじロボット', flock: '鳩の群れ' },
  festival: { low: '横だおしの太鼓', bar: 'ちょうちんの列', wall: '屋台', mover: 'ころがるだるま', critter: 'ちびおばけ', flock: 'コウモリの群れ' },
  kyoto: { low: '青竹の柵', bar: '小さな鳥居と のれん', wall: 'おまつりの山車', mover: '走ってくる人力車', critter: 'はっぴの子ぎつね', flock: '赤とんぼの群れ' },
  paris: { low: 'パンかごの台', bar: 'カフェの看板', wall: '花屋の売店', mover: 'バゲットを積んだ丸い車', critter: 'ベレー帽の子犬', flock: 'つばめの群れ' },
  newyork: { low: '工事の柵', bar: '光る矢印の看板', wall: 'スクールバス', mover: 'チェッカー柄のタクシー', critter: 'ニット帽のアライグマ', flock: 'フクロウの群れ' },
  cyber: { low: '矢印のキー', bar: 'レーザーの門', wall: '鍵つきのサーバー', mover: '走ってくる機械のマウス', critter: 'てんとう虫ロボット', flock: '羽のはえたメールの群れ' },
  snow: { low: '雪のつもった丸太', bar: 'つららのアーチ', wall: '大きな雪だるま', mover: 'ころがる雪玉', critter: 'ミニ雪だるま', flock: 'シマエナガの群れ' },
};

export const ITEM_RADIUS = 0.6;
/** 拾えるもの。power は durations[強化レベル] 秒つづく */
export const ITEMS = {
  shell: { name: '貝がら', kind: 'shell' },
  letter: { name: 'みくちゃん文字', kind: 'letter' },
  charm: { name: 'おまもり', kind: 'charm', text: 'ぶつかっても 1回 まもってくれる' }, // 時間では消えない
  yarn: { name: 'けいとだま', kind: 'throw' }, // とると、ボスに なげかえす
  magnet: { name: 'じしゃく', kind: 'power', durations: [7, 9, 11, 13, 16], text: '貝がらを すいよせる' },
  bubble: { name: 'あわバリア', kind: 'power', durations: [12, 15, 18, 22, 27], text: '1回だけ ぶつかっても平気' },
  double: { name: 'スコア2倍', kind: 'power', durations: [8, 10, 12, 15, 18], text: 'スコアが 2倍' },
  fever: { name: 'にじスター', kind: 'power', durations: [5, 6, 7, 8.5, 10], text: '巨大化して ぜんぶ はじきとばす' },
};
export const CHARM = { max: 3, first: 260, every: 520, shells: 10 }; // もてる数、道に出る間隔 (m)、もう もてないときに かわりにもらう貝がら
/** ボス。lead: 何秒先を走るか (落としてきた物を見てから、よけられる長さ)、first・every: けいとだまの出る間隔 (m)、fly: なげて とどくまでの秒数 */
export const BOSS = { lead: 1.6, first: 45, every: 78, fly: 0.5, dizzy: 1.3, stagger: 2.6, stomp: 6, window: 0.6, leap: 0.3, aim: [0.28, 1], aimLate: 0.19, call: 0.9, read: 2.2, high: 4.3, enter: 55, greet: 1.8, charms: 2 }; // さいごの 1 回。stagger: 立ちどまったボスに、何秒で走りつくか。stomp: この近さ (m) か、window 秒で とどく近さで とべば、leap 秒で頭に とびのる。aim: 道に出た足まで この秒数のあいだに とべば、ちょうど ふめる。aimLate: ふんで勝つボスは、ここまで おそくても ふめる。call: 「ゴー！」から何秒で、戦い方の ひとことを出すか。high: 2 段ジャンプでだけ とどく けいとだまの高さ。enter: 面の終わりに 何 m 先から出てくるか。greet: 出てきてから何秒で、戦い方の ひとことを出すか。charms: ボスに会ったとき、おまもりをいくつまで もどすか
/**
 * ボスへの当て方。
 * item: 道に出る物を取ると 1 回 (y: その高さ、throws: なげて とどいてから)。それ以外は、kind の障害物を on のやり方で切りぬけると 1 回 (kind がなければ何でも)。横に並んだ物は、まとめて 1 回
 * icon: 体力の印。daze: 当たったとき、目を回す秒数
 */
export const BOSS_WAYS = {
  yarn: { item: true, throws: true, icon: 'yarn', daze: 1.3 }, // けいとだまを取って なげかえす
  high: { item: true, throws: true, y: BOSS.high, icon: 'yarn', daze: 1.3 }, // 2 段ジャンプで とどく高さの けいとだまを取る
  light: { item: true, icon: 'lantern', daze: 0.6 }, // 消えた ちょうちんを ともす
  treasure: { item: true, icon: 'gem', daze: 0.6 }, // 落とした宝を ひろう
  stomp: { kind: 'critter', on: 'stomp', icon: 'foot', daze: 0.6 }, // 道に出てくる物を ふんづける (にせものは数えない)
  jump: { kind: 'mover', on: 'jump', icon: 'snowball', daze: 0.4 }, // ころがってくる物を とびこえる
  slide: { kind: 'bar', on: 'slide', icon: 'plug', daze: 0.6 }, // 下を すべりぬける
  dodge: { on: 'dodge', icon: 'bread', daze: 0 }, // なんでも よけきる
};
export const TREAT = { seconds: 8, min: 110, max: 190 }; // 区切りの門の手前の、ボーナスタイムの長さ
export const UPGRADE_PRICES = [200, 500, 1000, 2000]; // レベル 1→2, 2→3, …
export const LETTERS = ['み', 'く', 'ち', 'ゃ', 'ん'];

// nearMiss: つづけて決めるほど上がる (4 回目からは同じ)。overFlock: 2 段ジャンプで鳥の群れの上を越えた
export const SCORE = { perMeter: 1, shell: 10, stomp: 50, nearMiss: [25, 50, 75, 100], overFlock: 200, smash: 30, letter: 100, allLetters: 1000, boss: 300 };
export const COMBO = { window: 3.2, step: 5, maxMultiplier: 5 }; // step 回つなぐごとに倍率 +1

export const CONTINUE_PRICES = [100, 300]; // 1 回のプレイで続きから遊べる回数と値段

export const STORAGE = { save: 'mikuchan-save-v1', best: 'kani-jump-best' }; // best はトップページも読む
