// ステージ。1 つの章に違う街が 5 面。ことばと数字の表だけを置く (画面や three.js にはさわらない)。
//
// どの面も種が決まっていて、コースはいつも同じ。難しさの 3 つ (かんたん〜むずかしい) とは別で、面が進むほど むずかしくなる。
// 星は 3 つ。1 つ目は ボスに勝つこと、のこりの 2 つは targets。どれも 1 回取れば なくならず、別々の回で取ってもよい。

import { BOSS, BOSS_WAYS } from './config.js';

export const STAGES_PER_WORLD = 5;
export const STAR_REWARD = 30; // はじめて取った星 1 つで もらえる貝がら
export const HELP_AFTER = 3; // つづけて これだけ しっぱいしたら、あわバリアを もって始まる

const mix = (a, b, t) => a + (b - a) * t;

/** target: stat は sim.js の newStats の名前。text の # に数が入る */
const TARGETS = {
  gathered: { icon: 'shell', text: '貝がらを #まい あつめる' },
  smashes: { icon: 'fever', text: 'じゃまな物を #こ はじきとばす' },
  stomps: { icon: 'down', text: 'ちびキャラを #かい ふむ' },
  bestChain: { icon: 'down', text: 'つづけて #かい ふむ' },
  nearMiss: { icon: 'skip', text: 'ギリギリを #かい きめる' },
  lines: { icon: 'shell', text: '貝がらの みちを #かい とりきる' },
  bestMultiplier: { icon: 'up', text: 'コンボで スコア #ばいに する' },
};
const target = ([stat, goal]) => ({ stat, goal, icon: TARGETS[stat].icon, text: TARGETS[stat].text.replace('#', goal) });

/**
 * focus: よく出る障害物 (patterns.js の文字)。tier: 部品のいちばん上の段。deck: 部品表のどの段を見るか
 * length は 30 の倍数 (ゴールの門が、景色の区切りに立つ)
 */
const GOTANDA = [
  { name: 'とうきょうの あさ', length: 270, deck: 'easy', tier: 0, focus: '', seed: 2, targets: [['gathered', 20], ['lines', 1]] },
  { name: 'かいさつ ぴょん', length: 270, deck: 'easy', tier: 0, focus: 'Ll', seed: 4, targets: [['gathered', 20], ['nearMiss', 1]] },
  { name: 'スーツねこと ごあいさつ', length: 300, deck: 'easy', tier: 1, focus: 'Cc', seed: 127, targets: [['stomps', 2], ['gathered', 25]] },
  { name: 'タクシーが くるよ', length: 300, deck: 'tier', tier: 1, focus: 'Mm', seed: 6, targets: [['nearMiss', 1], ['gathered', 25]] },
  { name: 'ゆうやけ めぐろがわ', length: 300, deck: 'easy', tier: 1, focus: '', dusk: true, seed: 4, targets: [['gathered', 30], ['lines', 2]] },
];
const BEACH_TO_SNOW = [
  // なみうちビーチ
  { name: 'なみうちぎわを はしろう', length: 300, deck: 'easy', tier: 0, focus: '', seed: 3, targets: [['gathered', 25], ['lines', 1]] },
  { name: 'ぴょんぴょん なみうちぎわ', length: 330, deck: 'easy', tier: 1, focus: 'Ll', seed: 65, targets: [['gathered', 30], ['nearMiss', 1]] },
  { name: 'ヤドカリと あそぼう', length: 360, deck: 'easy', tier: 1, focus: 'Cc', seed: 1, targets: [['stomps', 3], ['gathered', 30]] },
  { name: 'ボートの あいだを ぬけて', length: 390, deck: 'easy', tier: 1, focus: 'W', seed: 53, targets: [['lines', 3], ['gathered', 45]] },
  { name: 'ゆうやけ ビーチ', length: 420, deck: 'easy', tier: 2, focus: '', dusk: true, seed: 5, targets: [['gathered', 50], ['nearMiss', 2]] },
  // にぎやかタウン
  { name: 'まちへ おでかけ', length: 420, deck: 'tier', tier: 0, focus: '', seed: 26, targets: [['gathered', 50], ['lines', 3]] },
  { name: 'ふみきり くぐって', length: 450, deck: 'tier', tier: 1, focus: 'Bb', seed: 20, targets: [['nearMiss', 2], ['gathered', 50]] },
  { name: 'くるまに ちゅうい', length: 480, deck: 'tier', tier: 1, focus: 'Mm', seed: 42, targets: [['nearMiss', 3], ['lines', 4]] },
  { name: 'ロボットの ぎょうれつ', length: 510, deck: 'tier', tier: 1, focus: 'Cc', seed: 63, targets: [['stomps', 5], ['bestChain', 2]] },
  { name: 'ゆうぐれの かえりみち', length: 540, deck: 'tier', tier: 2, focus: '', dusk: true, seed: 25, targets: [['gathered', 60], ['bestMultiplier', 2]] },
  // よるの おまつり
  { name: 'ちょうちんの みち', length: 540, deck: 'tier', tier: 2, focus: 'Bb', seed: 72, targets: [['gathered', 60], ['lines', 4]] },
  { name: 'たいこを とびこえろ', length: 570, deck: 'tier', tier: 2, focus: 'Ll', seed: 28, targets: [['nearMiss', 3], ['bestMultiplier', 2]] },
  { name: 'おばけ ふみふみ', length: 600, deck: 'tier', tier: 2, focus: 'Cc', seed: 48, targets: [['stomps', 8], ['bestChain', 3]] },
  { name: 'コウモリの よる', length: 630, deck: 'tier', tier: 2, focus: 'Ff', seed: 36, targets: [['gathered', 70], ['nearMiss', 3]] },
  { name: 'おまつり だいこうしん', length: 660, deck: 'tier', tier: 3, focus: '', seed: 69, targets: [['lines', 4], ['bestMultiplier', 2]] },
  // ゆきの くに
  { name: 'まっしろな みち', length: 660, deck: 'tier', tier: 3, focus: 'Ll', seed: 48, targets: [['gathered', 75], ['nearMiss', 3]] },
  { name: 'ころがる ゆきだま', length: 690, deck: 'tier', tier: 3, focus: 'Mm', seed: 56, targets: [['nearMiss', 4], ['lines', 5]] },
  { name: 'つららの トンネル', length: 720, deck: 'tier', tier: 3, focus: 'BbW', seed: 55, targets: [['gathered', 85], ['bestMultiplier', 3]] },
  { name: 'シマエナガの むれ', length: 750, deck: 'tier', tier: 4, focus: 'Ff', seed: 17, targets: [['nearMiss', 5], ['gathered', 75]] },
  { name: 'ゆうやけの ゆきみち', length: 780, deck: 'tier', tier: 4, focus: '', dusk: true, seed: 2, targets: [['stomps', 7], ['bestMultiplier', 3]] },
];

const KYOTO = [
  { name: 'もみじの さんぽみち', length: 540, deck: 'tier', tier: 1, focus: '', seed: 22, targets: [['gathered', 60], ['lines', 3]] },
  { name: 'とりいを くぐって', length: 540, deck: 'tier', tier: 2, focus: 'Bb', seed: 48, targets: [['nearMiss', 3], ['gathered', 55]] },
  { name: 'じんりきしゃが とおります', length: 540, deck: 'tier', tier: 1, focus: 'Mm', seed: 6, targets: [['nearMiss', 3], ['lines', 3]] },
  { name: 'こぎつねと かくれんぼ', length: 540, deck: 'tier', tier: 2, focus: 'Cc', seed: 11, targets: [['stomps', 6], ['bestChain', 2]] },
  { name: 'ゆうやけ ごじゅうのとう', length: 540, deck: 'tier', tier: 2, focus: '', dusk: true, seed: 14, targets: [['gathered', 60], ['bestMultiplier', 2]] },
];
const PARIS = [
  { name: 'ボンジュール！ パリ', length: 780, deck: 'tier', tier: 3, focus: '', seed: 71, targets: [['gathered', 80], ['lines', 5]] },
  { name: 'パンやさんの かど', length: 780, deck: 'tier', tier: 3, focus: 'Ll', seed: 32, targets: [['nearMiss', 4], ['gathered', 75]] },
  { name: 'カフェの ひるさがり', length: 780, deck: 'tier', tier: 3, focus: 'W', seed: 16, targets: [['lines', 5], ['bestMultiplier', 3]] },
  { name: 'おしゃれな なかまたち', length: 780, deck: 'tier', tier: 4, focus: 'Cc', seed: 18, targets: [['stomps', 7], ['bestChain', 3]] },
  { name: 'エッフェルとうの ゆうぐれ', length: 780, deck: 'tier', tier: 4, focus: '', dusk: true, seed: 113, targets: [['gathered', 85], ['nearMiss', 4]] },
];
const NEWYORK = [
  { name: 'ネオンの おおどおり', length: 810, deck: 'tier', tier: 3, focus: '', seed: 16, targets: [['gathered', 85], ['lines', 5]] },
  { name: 'きいろい タクシー', length: 810, deck: 'tier', tier: 4, focus: 'Mm', seed: 18, targets: [['nearMiss', 5], ['gathered', 80]] },
  { name: 'まてんろうの たにま', length: 810, deck: 'tier', tier: 4, focus: 'W', seed: 81, targets: [['lines', 5], ['bestMultiplier', 3]] },
  { name: 'おおきな はしを わたれ', length: 810, deck: 'tier', tier: 4, focus: 'Bb', seed: 15, targets: [['nearMiss', 5], ['gathered', 80]] },
  { name: 'ねむらない まち', length: 810, deck: 'tier', tier: 4, focus: 'Ff', dusk: true, seed: 33, targets: [['stomps', 6], ['gathered', 85]] },
];
const CYBER = [
  { name: 'でんのうせかいへ ようこそ', length: 840, deck: 'tier', tier: 4, focus: '', seed: 74, targets: [['gathered', 90], ['lines', 5]] },
  { name: 'レーザーを くぐれ', length: 840, deck: 'tier', tier: 4, focus: 'Bb', seed: 142, targets: [['nearMiss', 5], ['gathered', 85]] },
  { name: 'バグを ふみふみ', length: 840, deck: 'tier', tier: 4, focus: 'Cc', seed: 48, targets: [['stomps', 8], ['bestChain', 3]] },
  { name: 'データの はやせ', length: 840, deck: 'tier', tier: 4, focus: 'Mm', seed: 11, targets: [['lines', 6], ['bestMultiplier', 3]] },
  { name: 'ファイアウォール とっぱ', length: 840, deck: 'tier', tier: 4, focus: 'W', dusk: true, seed: 42, targets: [['nearMiss', 6], ['gathered', 90]] },
];
/** 旅の終わりの海 */
const HOME = [
  { name: 'なつかしい なみの おと', length: 870, deck: 'tier', tier: 4, focus: '', seed: 77, targets: [['gathered', 90], ['lines', 6]] },
  { name: 'かいがらの たからもの', length: 870, deck: 'tier', tier: 4, focus: 'Ll', seed: 34, targets: [['gathered', 100], ['lines', 6]] },
  { name: 'なかまと かけっこ', length: 870, deck: 'tier', tier: 4, focus: 'Cc', seed: 110, targets: [['stomps', 8], ['bestChain', 3]] },
  { name: 'カモメと きょうそう', length: 900, deck: 'tier', tier: 4, focus: 'Ff', seed: 89, targets: [['nearMiss', 6], ['bestMultiplier', 3]] },
  { name: 'おかえり、みくちゃん', length: 900, deck: 'tier', tier: 4, focus: '', dusk: true, seed: 84, targets: [['gathered', 100], ['bestMultiplier', 3]] },
];

/**
 * 旧版のコース表。from: その key の何面目から始まるか。key: 記録に使う面の名前の頭 (いちど決めたら変えない。並びが変わっても、取った星がなくならない)
 * chapters: もとの街の順。以前の星とコースの id を読み出すために残す
 * t: 速さと すき間の決まる むずかしさ。0 = なみうちぎわを はしろう、1 = ゆうやけの ゆきみち
 */
const COURSES = [
  { key: 'g', chapters: ['gotanda'], rows: GOTANDA, t: (i) => -0.16 + 0.03 * i },
  { key: '', chapters: ['beach', 'town'], rows: BEACH_TO_SNOW.slice(0, 10), t: (i) => i / (BEACH_TO_SNOW.length - 1) },
  { key: 'k', chapters: ['kyoto'], rows: KYOTO, t: (i) => 0.482 + 0.008 * i },
  { key: '', from: 10, chapters: ['festival', 'snow'], rows: BEACH_TO_SNOW.slice(10), t: (i) => i / (BEACH_TO_SNOW.length - 1) },
  { key: 'p', chapters: ['paris'], rows: PARIS, t: (i) => 1.006 + 0.006 * i },
  { key: 'n', chapters: ['newyork'], rows: NEWYORK, t: (i) => 1.036 + 0.006 * i },
  { key: 'c', chapters: ['cyber'], rows: CYBER, t: (i) => 1.066 + 0.006 * i },
  { key: 'h', chapters: ['home'], rows: HOME, t: (i) => 1.096 + 0.006 * i },
];
const ALL = COURSES.flatMap(({ key, from = 0, chapters, rows, t }) => rows.map((r, k) => {
  const i = k + from;
  const chapter = chapters[Math.floor(k / STAGES_PER_WORLD)];
  return { ...r, key, chapter, t: t(i), id: `${key}${Math.floor(i / STAGES_PER_WORLD) + 1}-${(i % STAGES_PER_WORLD) + 1}`, world: chapter === 'home' ? 'beach' : chapter };
}));
/** ボスの種類（開発用の確認画面でも使う） */
export const CHAPTERS = COURSES.flatMap((c) => c.chapters);

/**
 * 街ごとのボスとボーナス。どの面も、走りきると その街のボスが出て、勝つとクリア。章の最後の面だけ、ボスが強い。
 * ボスは、当て方 (by) で hp 回 当てると勝ち (hp は、章の最後の面の数。ほかの面は半分)
 * tricks: 得意技の名前 (patterns.js の部品の段の名前)。勝つまでに技が 2 つ増える
 * by: 当て方 (config.js の BOSS_WAYS)。3 つ並べると、技が増えるたびに当て方も変わる
 * finish: 当て終わると ふらふらになり、さいごに ふんづけて勝つ。chase: こちらへ来るのではなく、にげるボスを追いかける。every: 取る物の間隔 (m)
 * soft: 踏むと高くはねる障害物の種類 (ぶつかる物ではなく、高い けいとだまへの ふみ台)
 * icon: 体力の印。tip: 面をえらぶ画面の ひとこと (# に回数が入る)。call: 戦い方の ひとこと。はじめに大きく、あとは戦っている間ずっと画面の下に出す (by が 3 つなら、技が増えるたびに 1 つずつ)
 * ボーナスは、ぶつかっても平気。shells = 貝がらだけの道、fever = ずっと大きいまま はじきとばす
 */
const EXTRAS = {
  gotanda: { boss: 'ネコ ぶちょう', hp: 3, tricks: 'neko', finish: true, call: 'けいとだまを とって なげかえせ！', bonus: 'shells', name: 'さくらの 貝がらロード' },
  beach: { boss: 'タコ せんちょう', hp: 8, tricks: 'tako', by: 'stomp', tip: 'すなから でた タコの あしを、#本 ふんづけよう！', call: 'でてきた あしを ふんづけろ！', bonus: 'fever', name: 'なみうち だいばくそう' },
  town: { boss: 'おそうじロボ', hp: 3, tricks: 'robo', by: 'high', soft: 'low', every: 1, tip: 'ゴミぶくろを ふんで たかく はね、けいとだまを #つ くちに つめよう！', call: 'ゴミぶくろを ふんで たかく はねろ！', bonus: 'shells', name: 'しょうてんがい 貝がらまつり' },
  kyoto: { boss: 'きゅうびの キツネ', hp: 4, tricks: 'kitsune', by: 'stomp', icon: 'fox', tip: 'しっぽを ふっているのが ほんもの。#かい ふんづけよう！', call: 'しっぽが うごく ほんものを ふめ！', bonus: 'fever', name: 'もみじ だいばくそう' },
  festival: { boss: 'おばけ ちょうちん', hp: 8, tricks: 'chochin', by: 'light', every: 42, tip: 'きえた ちょうちんに さわって、#つ ともそう！', call: 'ちょうちんに さわって あかりを ともせ！', bonus: 'shells', name: 'よぞらの 貝がらみこし' },
  snow: { boss: 'ゆきだるま だいおう', hp: 8, tricks: 'yuki', by: 'jump', tip: 'ころがる ゆきだまを とびこえると、だいおうが とけていくよ！', call: 'ゆきだまを とびこえろ！', bonus: 'fever', name: 'ゆきけむり だいばくそう' },
  paris: { boss: 'パンやの クマ', hp: 10, tricks: 'pan', by: 'dodge', tip: 'とんでくる パンを #かい よけきれば、パンが なくなるよ！', call: 'パンが なくなるまで よけろ！', bonus: 'shells', name: 'シャンゼリゼの 貝がらパレード' },
  newyork: { boss: 'かいとう アライグマ', hp: 6, tricks: 'kaitou', by: 'treasure', every: 42, chase: true, finish: true, tip: 'おとした たからを #つ ひろって おいつき、さいごは ふんづけよう！', call: 'たからを ひろって おいかけろ！', bonus: 'fever', name: 'ネオン だいばくそう' },
  cyber: { boss: 'バグの おうさま', hp: 8, tricks: 'bagu', by: 'slide', tip: 'ケーブルの したを すべって、コンセントを #つ ぬこう！', call: 'すべりこんで コンセントを ぬけ！', bonus: 'shells', name: '貝がらデータ とりほうだい' },
  home: { boss: 'ヤドカリの おうさま', hp: 6, tricks: 'yado', by: ['high', 'stomp', 'jump'], finish: true, icon: 'spiral', tip: 'いままでの わざを ぜんぶ つかって、おうさまの からを わろう！', call: ['たかい けいとだまは 2だん ジャンプ！', 'こんどは ハサミを ふんづけろ！', 'ころがる 貝を とびこえろ！'], bonus: 'fever', name: 'みんなで だいばくそう' },
};
/** 章のボス。full: 章の最後の面の、強いほう */
function bossOf(chapter, full) {
  const { boss: name, hp: most, tricks, by = 'yarn', finish = false, chase = false, soft = null, every = BOSS.every, tip = 'けいとだまを とると なげかえすよ。#かい あてて、さいごは ふんづけよう！', call = null, icon } = EXTRAS[chapter];
  const ways = [by].flat();
  const hp = full ? most : Math.ceil(most / 2);
  return { name, hp, tricks, ways, finish, chase, soft, every, icon: icon ?? BOSS_WAYS[ways[0]].icon, tip: tip.replace('#', hp), calls: [call].flat() };
}

// 1 章 5 面、ボスは 1 体につき 1 回。街の順は CHAPTERS と同じ。
// 左から、記録の id、街とおつかいの id、コースの id と変える所。
// sight: 道のり at m の所に、その景色を置く (variant は layout の番号)。1-3 は、障害物のない所に ふみきりが来て、かならず電車が走る。
// 記録は街に付ける。途中の記録からでも、前に倒したボスに戻らない。コースは面の番号に付け、先の面ほど長く速くする。
export const GROUPS = ['gotanda', 'home'];
const JOURNEY = [
  ['g1-1', 'g1-1', 'g1-1'], ['g1-2', '1-1', 'g1-2'], ['g1-3', '2-1', 'g1-3', { sight: { variant: 4, at: 165 } }], ['g1-5', 'k1-1', 'g1-4'],
  // 50 面から短くしても、1-5 から 2-1 でいきなり速くならないようにする。
  // 10 面でも全ミッションの目標に届く並びにする。
  ['g1-4', '3-1', 'g1-5', { t: 0.12, length: 360, deck: 'tier', seed: 367 }],
  ['4-2', '4-1', '3-5', { t: 0.30, length: 450, tier: 2, seed: 7 }],
  ['4-1', 'p1-1', '4-1', { t: 0.48, length: 540, tier: 2, focus: '', seed: 2844 }],
  ['3-5', 'n1-1', '4-2', { t: 0.68, length: 660, seed: 151 }],
  ['4-3', 'c1-1', '4-3', { t: 0.88, length: 780, seed: 268 }],
  ['h1-5', 'h1-5', 'h1-5', { seed: 37 }],
];

function makeStage({ id, t, length, deck, tier, focus, seed, targets, sight = null }, visit, index) {
  const group = GROUPS[Math.floor(index / STAGES_PER_WORLD)];
  const { chapter, world, name, dusk = false } = ALL.find((s) => s.id === visit);
  const startSpeed = mix(9.5, 17, t);
  return {
    index, id, group, visit, chapter, world,
    label: `${Math.floor(index / STAGES_PER_WORLD) + 1}-${(index % STAGES_PER_WORLD) + 1}`, // 画面に出す番号
    name, length, dusk, seed, sight,
    boss: bossOf(chapter, index % STAGES_PER_WORLD === STAGES_PER_WORLD - 1), // length m 走ると出てくる
    stars: [{ text: 'ボスに かつ', stat: null, goal: 1, icon: 'home' }, ...targets.map(target)],
    // config.js の DIFFICULTIES の 1 行と同じ形
    difficulty: {
      id: 'stage', name: 'ステージ',
      startSpeed, maxSpeed: startSpeed + mix(2, 6, t), speedPerMeter: 0.007,
      tempo: [mix(1.4, 1.08, t), mix(1.3, 0.98, t)], gap: [mix(1.4, 0.8, t), mix(1.1, 0.68, t)],
      ramp: length, streak: Math.round(mix(3, 5, Math.max(0, t))),
      tiers: [deck], tierStart: Array(tier + 1).fill(0), tierWeight: [1, 0.8, 0.5, 0.3, 0.2],
      approach: mix(0.6, 1, Math.min(1, t * 2.5)), gift: null, charms: 1, focus,
    },
  };
}
export const STAGES = JOURNEY.map(([id, visit, course, changes], index) => makeStage({ ...ALL.find((s) => s.id === course), ...changes, id }, visit, index));

/** 開発用のお話の確認だけに使う旧版の場面。ステージえらびには並べない。 */
export const pastScenes = (lap) => ALL.filter((s) => s.id.endsWith(`-${lap}`)).map((s) => ({ ...s, visit: s.id }));

const lastOf = (group) => STAGES.findLast((s) => s.group === group);
const starsFor = (first, rows) => [{ text: first, stat: null, goal: 1, icon: 'home' }, ...rows.map(target)];
const baseOf = (chapter) => {
  const row = ALL.findLast((s) => s.chapter === chapter);
  const { seed, difficulty } = makeStage(row, row.id, 0);
  const index = STAGES.find((s) => s.chapter === chapter).index;
  const world = chapter === 'home' ? 'beach' : chapter;
  return { index, group: chapter, chapter, world, seed, dusk: false, difficulty: { ...difficulty, focus: '' } };
};
// 5 面目の変更でボーナスの並びが変わらないよう、別に決める。
// どの色でも 1 レーンだけでは星 3 にならず、貝や障害物を追えば届く並び。
const BONUS_SEEDS = {
  gotanda: 4, beach: 5, town: 20, kyoto: 140, festival: 76,
  snow: 193, paris: 329, newyork: 144, cyber: 130, home: 301,
};
const bonusOf = (chapter) => {
  const { bonus, name } = EXTRAS[chapter];
  const base = baseOf(chapter);
  if (chapter === 'home') base.world = 'festival'; // 海での再会のあとは、みんなでおまつりへ
  return {
    ...base, index: lastOf(chapter).index, id: `bonus-${chapter}`, label: 'ボーナス', name, bonus, seed: BONUS_SEEDS[chapter], length: 420,
    stars: starsFor('ゴールする', bonus === 'fever' ? [['smashes', 10], ['smashes', 16]] : [['gathered', 40], ['gathered', 70]]),
    difficulty: { ...base.difficulty, charms: 0, ...(bonus === 'fever' ? { gap: [0.25, 0.15], streak: 99 } : {}) },
  };
};
/** ボスとだけ戦う面。遊ぶ順には入らない (?boss= と ?watch で見るとき・テスト・前の版でボスに勝った記録) */
const DUELS = CHAPTERS.map((chapter) => {
  const base = baseOf(chapter);
  const boss = bossOf(chapter, true);
  return { ...base, id: `boss-${chapter}`, label: 'ボス', name: boss.name, boss, length: 0, stars: starsFor('ボスに かつ', [['gathered', 10], ['nearMiss', 1]]), difficulty: { ...base.difficulty, charms: 2 } };
});
/** スタートからは通常面だけ。章末のボーナスは「ステージ」から好きなときに遊べる。 */
export const ROUTE = STAGES;
const BONUSES = GROUPS.map(bonusOf);
export const PLAYABLE = [...STAGES, ...BONUSES];
export const stageById = (id) => PLAYABLE.find((s) => s.id === id) ?? DUELS.find((s) => s.id === id);
export const nextStage = (stage, records = {}) => ROUTE.includes(stage)
  ? ROUTE.find((s) => s.index > stage.index && !isCleared(records, s)) ?? null : null;
export const stagesOf = (group) => PLAYABLE.filter((s) => s.group === group);

// ---- 記録。{ 面の id: 取った星 (1 つ目 = 1、2 つ目 = 2、3 つ目 = 4 の足し算) } ----

export const hasStar = (records, stage, n) => Boolean((records[stage.id] ?? 0) & (1 << n));
export const starsOf = (records, stage) => stage.stars.filter((_, n) => hasStar(records, stage, n)).length;
export const totalStars = (records) => PLAYABLE.reduce((sum, s) => sum + starsOf(records, s), 0);
export const isCleared = (records, stage) => hasStar(records, stage, 0);
/** 取った星はそのまま。ボーナスはその章の 5 面目で開く。 */
export function isOpen(records, stage) {
  if (!stage) return false;
  if (stage.bonus) return isCleared(records, lastOf(stage.group));
  return stage.index === 0 || isCleared(records, stage) || isCleared(records, ROUTE[stage.index - 1]);
}
/** 以前の長い旅の途中でも、まだ倒していないボスから。全クリアなら面選択の先頭。 */
export const currentStage = (records) => ROUTE.find((s) => !isCleared(records, s)) ?? ROUTE[0];
export const allCleared = (records) => ROUTE.every((s) => isCleared(records, s));

/** 別のタブが先に進んだときも、結果画面を開いた時点の行き先を使い回さない。 */
export function resultTarget(stage, cleared, records) {
  if (!cleared) return isOpen(records, stage) ? stage : null;
  if (!isCleared(records, stage)) return null;
  const next = nextStage(stage, records);
  return isOpen(records, next) ? next : null;
}

/** その街のボスから文字を取りかえしたか。旧版のボスだけの面での勝利も残す。 */
const stageOf = (chapter) => STAGES.find((s) => s.chapter === chapter);
export const beatBossOf = (records, chapter) => isCleared(records, stageOf(chapter)) || Boolean(records[`boss-${chapter}`]);

/** 以前の記録があっても、ボスを倒す前に先の思い出を流さない。 */
export function reachedBoss(stage, chapter, cleared) {
  const target = stageOf(chapter);
  return stage.index > target.index || (stage.index === target.index && (cleared || Boolean(stage.bonus)));
}

/** 走りの結果で取れた星。cleared: クリアしたか */
export const earned = (stage, stats, cleared) => (cleared ? stage.stars.reduce((sum, { stat, goal }, n) => sum | (stat === null || stats[stat] >= goal ? 1 << n : 0), 0) : 0);

// 今は選べない旧版の星も端末には残す。合計と再開位置には遊べる面だけを使う。
const recordIds = [...ALL.map((s) => s.id), ...CHAPTERS.flatMap((c) => [`bonus-${c}`, `boss-${c}`])];
export function parseStages(raw) {
  const v = typeof raw === 'object' && raw !== null ? raw : {};
  return Object.fromEntries(recordIds.filter((id) => Number.isInteger(v[id]) && v[id] & 1).map((id) => [id, v[id] & 7]));
}
