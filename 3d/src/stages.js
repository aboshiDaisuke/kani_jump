// ステージ。1 つの世界に 5 面ずつ。ことばと数字の表だけを置く (画面や three.js にはさわらない)。
//
// どの面も種が決まっていて、コースはいつも同じ。難しさの 3 つ (かんたん〜むずかしい) とは別で、面が進むほど むずかしくなる。
// 星は 3 つ。1 つ目は ゴールすること、のこりの 2 つは targets。どれも 1 回取れば なくならず、別々の回で取ってもよい。

export const STAGES_PER_WORLD = 5;
export const STAR_REWARD = 30; // はじめて取った星 1 つで もらえる貝がら
export const HELP_AFTER = 3; // つづけて これだけ しっぱいしたら、あわバリアを もって始まる

const mix = (a, b, t) => a + (b - a) * t;

/** target: stat は sim.js の newStats の名前。text の # に数が入る */
const TARGETS = {
  gathered: { icon: 'shell', text: '貝がらを #まい あつめる' },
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
  { name: 'スーツねこと ごあいさつ', length: 300, deck: 'easy', tier: 1, focus: 'Cc', seed: 5, targets: [['stomps', 2], ['gathered', 25]] },
  { name: 'タクシーが くるよ', length: 300, deck: 'tier', tier: 1, focus: 'Mm', seed: 6, targets: [['nearMiss', 1], ['gathered', 25]] },
  { name: 'ゆうやけ めぐろがわ', length: 300, deck: 'easy', tier: 1, focus: '', dusk: true, seed: 4, targets: [['gathered', 30], ['lines', 2]] },
];
const BEACH_TO_SNOW = [
  // なみうちビーチ
  { name: 'はじめの いっぽ', length: 300, deck: 'easy', tier: 0, focus: '', seed: 3, targets: [['gathered', 25], ['lines', 1]] },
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
  { name: 'ちょうちんの みち', length: 540, deck: 'tier', tier: 2, focus: 'Bb', seed: 48, targets: [['gathered', 60], ['lines', 4]] },
  { name: 'たいこを とびこえろ', length: 570, deck: 'tier', tier: 2, focus: 'Ll', seed: 28, targets: [['nearMiss', 3], ['bestMultiplier', 2]] },
  { name: 'おばけ ふみふみ', length: 600, deck: 'tier', tier: 2, focus: 'Cc', seed: 48, targets: [['stomps', 8], ['bestChain', 3]] },
  { name: 'コウモリの よる', length: 630, deck: 'tier', tier: 2, focus: 'Ff', seed: 36, targets: [['gathered', 70], ['nearMiss', 3]] },
  { name: 'おまつり だいこうしん', length: 660, deck: 'tier', tier: 3, focus: '', seed: 69, targets: [['lines', 4], ['bestMultiplier', 2]] },
  // ゆきの くに
  { name: 'まっしろな みち', length: 660, deck: 'tier', tier: 3, focus: 'Ll', seed: 48, targets: [['gathered', 75], ['nearMiss', 3]] },
  { name: 'ころがる ゆきだま', length: 690, deck: 'tier', tier: 3, focus: 'Mm', seed: 56, targets: [['nearMiss', 4], ['lines', 5]] },
  { name: 'つららの トンネル', length: 720, deck: 'tier', tier: 3, focus: 'BbW', seed: 55, targets: [['gathered', 85], ['bestMultiplier', 3]] },
  { name: 'シマエナガの むれ', length: 750, deck: 'tier', tier: 4, focus: 'Ff', seed: 17, targets: [['nearMiss', 5], ['gathered', 75]] },
  { name: 'さいごの ぼうけん', length: 780, deck: 'tier', tier: 4, focus: '', dusk: true, seed: 2, targets: [['stomps', 7], ['bestMultiplier', 3]] },
];

/**
 * 遊ぶ順。key: 記録に使う面の名前の頭 (いちど決めたら変えない。並びが変わっても、取った星がなくならない)
 * t: 速さと すき間の決まる むずかしさ。0 = はじめの いっぽ、1 = さいごの ぼうけん
 */
const COURSES = [
  { key: 'g', worlds: ['gotanda'], rows: GOTANDA, t: (i) => -0.16 + 0.03 * i },
  { key: '', worlds: ['beach', 'town', 'festival', 'snow'], rows: BEACH_TO_SNOW, t: (i) => i / (BEACH_TO_SNOW.length - 1) },
];
const ALL = COURSES.flatMap(({ key, worlds, rows, t }) => rows.map((r, i) => ({
  ...r, t: t(i), id: `${key}${Math.floor(i / STAGES_PER_WORLD) + 1}-${(i % STAGES_PER_WORLD) + 1}`, world: worlds[Math.floor(i / STAGES_PER_WORLD)],
})));
/** ステージえらびに並べる世界の順 */
export const STAGE_WORLDS = COURSES.flatMap((c) => c.worlds);

export const STAGES = ALL.map(({ id, world, t, name, length, deck, tier, focus, dusk = false, seed, targets }, index) => {
  const startSpeed = mix(9.5, 17, t);
  return {
    index, id, world,
    label: `${Math.floor(index / STAGES_PER_WORLD) + 1}-${(index % STAGES_PER_WORLD) + 1}`, // 画面に出す番号
    name, length, dusk, seed,
    stars: [{ text: 'ゴールする', stat: null, goal: 1, icon: 'home' }, ...targets.map(target)],
    // config.js の DIFFICULTIES の 1 行と同じ形
    difficulty: {
      id: 'stage', name: 'ステージ',
      startSpeed, maxSpeed: startSpeed + mix(2, 6, t), speedPerMeter: 0.007,
      tempo: [mix(1.4, 1.08, t), mix(1.3, 0.98, t)], gap: [mix(1.4, 0.8, t), mix(1.1, 0.68, t)],
      ramp: length, streak: Math.round(mix(3, 5, Math.max(0, t))),
      tiers: [deck], tierStart: Array(tier + 1).fill(0), tierWeight: [1, 0.8, 0.5, 0.3, 0.2],
      approach: mix(0.6, 1, Math.min(1, t * 2.5)), gift: null, focus,
    },
  };
});

export const stageById = (id) => STAGES.find((s) => s.id === id);
export const nextStage = (stage) => STAGES[stage.index + 1] ?? null;
export const stagesOf = (world) => STAGES.filter((s) => s.world === world);

// ---- 記録。{ 面の id: 取った星 (1 つ目 = 1、2 つ目 = 2、3 つ目 = 4 の足し算) } ----

export const hasStar = (records, stage, n) => Boolean((records[stage.id] ?? 0) & (1 << n));
export const starsOf = (records, stage) => stage.stars.filter((_, n) => hasStar(records, stage, n)).length;
export const totalStars = (records) => STAGES.reduce((sum, s) => sum + starsOf(records, s), 0);
export const isCleared = (records, stage) => hasStar(records, stage, 0);
/** 1 つ前の面を クリアすると開く */
export const isOpen = (records, stage) => stage.index === 0 || isCleared(records, stage) || isCleared(records, STAGES[stage.index - 1]);
/** まだ クリアしていない、いちばん手前の面。全部クリアしていれば、星が のこっている面 */
export const currentStage = (records) => STAGES.find((s) => !isCleared(records, s)) ?? STAGES.find((s) => starsOf(records, s) < 3) ?? STAGES[0];

/** 走りの結果で取れた星。cleared: ゴールしたか */
export const earned = (stage, stats, cleared) => (cleared ? stage.stars.reduce((sum, { stat, goal }, n) => sum | (stat === null || stats[stat] >= goal ? 1 << n : 0), 0) : 0);

/** 端末から読んだ物を、正しい形に直す */
export function parseStages(raw) {
  const v = typeof raw === 'object' && raw !== null ? raw : {};
  return Object.fromEntries(STAGES.filter((s) => Number.isInteger(v[s.id]) && v[s.id] & 1).map((s) => [s.id, v[s.id] & 7]));
}
