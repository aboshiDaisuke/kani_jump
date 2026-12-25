// 画質の段と、自動で段を下げる判断。three.js にはさわらないので、架空のパソコンでテストできる (test/quality.test.js)。

/**
 * 画質の段。重さはほぼ「描く点の数」で決まる (M4 で約 400 万点から 60fps を割る) ので、画面が大きくても pixels を超えないようにする。
 * ratio は 1px あたりの細かさの上限。1 より下は、小さい画面の弱いパソコンのため (min より少なくはしない)
 */
export const LEVELS = [
  { quality: 'high', ratio: 2, pixels: 3.0e6 },
  { quality: 'high', ratio: 1.6, pixels: 2.1e6 },
  { quality: 'high', ratio: 1.3, pixels: 1.4e6 },
  { quality: 'low', ratio: 1.3, pixels: 1.4e6 },
  { quality: 'low', ratio: 1, pixels: 0.9e6 },
  { quality: 'low', ratio: 0.8, pixels: 0.6e6, min: 0.3e6 },
  { quality: 'low', ratio: 0.65, pixels: 0.4e6, min: 0.3e6 },
];
export const LOW = 3; // 設定で「かるい」を選んだときの、はじめの段

const LOW_COST = 0.8; // 同じ点の数でも、low は high の約 8 割の重さ (測った値)
// 1 コマに使える時間 (60fps なら 16.7ms) に対する割合
const TARGET = 0.78; // 段を選ぶとき、ねらう重さ。残りは、ブラウザがページを重ね合わせるぶん
const START = 1.08; // はじめに測って、これより重ければ下げる (描き終わりを待って測るので少し長めに出る。きわどいときは遊びながら決める)
const LIGHT = 0.54; // これより軽いのにおくれるなら、絵のせいとは限らない
const FINE = 2; // 60fps は出ているが、144Hz などのモニターの速さには足りないとき、下げてよい段の下限 (材質は high のまま)
const PROBES = 3; // 段を下げる前に、重さを測るコマの数
const TRIALS = 2; // 絵は軽いのにおくれるとき、ためしに下げる回数
const RECHECK = 5; // 絵のせいではなかったとき、次に見るまでの秒数

/** 段 i のとき、1px をいくつの点で描くか */
export function ratioOf(i, { width, height, dpr }) {
  const { ratio, pixels, min = 0 } = LEVELS[i];
  const area = width * height;
  return Math.min(dpr, Math.max(Math.min(ratio, Math.sqrt(pixels / area)), Math.sqrt(min / area)));
}

/** 段 i の重さの目安 (点の数) */
function load(i, screen) {
  return ratioOf(i, screen) ** 2 * screen.width * screen.height * (LEVELS[i].quality === 'low' ? LOW_COST : 1);
}

/** いまの段の重さを rate 倍にしたいとき、次に試す段。軽くならない段はとばす。もう下がないときは、いまの段のまま */
export function lowerFrom(level, rate, screen, floor = LEVELS.length - 1) {
  const goal = load(level, screen) * Math.min(1, rate);
  let best = level;
  for (let i = level + 1; i <= floor; i++) {
    if (load(i, screen) > load(best, screen) * 0.97) continue;
    best = i;
    if (load(i, screen) <= goal) break;
  }
  return best;
}

/**
 * 自動画質。1 秒ごとに見て、おくれたコマが多ければ、絵の重さを測って合う段まで下げる。上げることはない。
 * api: { level(), screen(), setLevel(段), measure() → 1 コマの ms, period: モニターの更新の間隔 (ms) }
 */
export function createAuto({ level, screen, setLevel, measure, period = 1000 / 60 }) {
  const budget = Math.max(1000 / 60, period); // 30Hz のモニターや省電力なら、30fps でおくれていない
  const quick = period < 14; // 60Hz より速いモニター
  let time; let frames; let late; let skips; let costs;
  let onlyQuick = false; // 60fps は出ていて、モニターの速さにだけ足りない
  let share = 0; // 直前の 1 秒で、おくれたコマの割合
  let trials = 0;
  let before = Infinity; // ためしに下げたときの share
  const rest = (seconds = 0.4) => { time = -seconds; frames = 0; late = 0; skips = 0; costs = null; }; // 切りかえ直後は数えない
  rest();

  function lower(rate, floor) {
    const next = lowerFrom(level(), rate, screen(), floor);
    if (next === level()) return rest(RECHECK);
    setLevel(next);
    rest();
  }

  return {
    rest,

    /** 遊びはじめる前に測って、合う段まで下げておく */
    tune() {
      trials = 0;
      before = Infinity;
      for (;;) {
        const cost = measure();
        const next = cost > budget * START ? lowerFrom(level(), (budget * TARGET) / cost, screen()) : level();
        if (next === level()) break;
        setLevel(next);
      }
      rest();
    },

    /** このコマで重さを測るか。測ったら probed へ */
    get probing() { return !!costs; },
    probed(cost) {
      costs.push(cost);
      if (costs.length < PROBES) return;
      const best = Math.min(...costs);
      if (onlyQuick) {
        if (best < period * LIGHT) rest(RECHECK);
        else lower((period * TARGET) / best, FINE);
      } else if (best >= budget * LIGHT) {
        lower((budget * TARGET) / best);
      } else if (trials < TRIALS && share < before * 0.7) { // 4K の重ね合わせで いっぱいなのかもしれない。下げて楽になるなら続ける
        trials += 1;
        before = share;
        lower(share > 0.8 ? 0.5 : 1); // ほとんどのコマがおくれるなら、大きく
      } else rest(RECHECK); // 下げても変わらなかった。ほかのアプリなどのせい
    },

    watch(dt) {
      if (costs) return;
      time += dt;
      if (time < 0) return;
      frames += 1;
      if (dt * 1000 > budget * 1.2) late += 1;
      if (dt * 1000 > period * 1.5) skips += 1;
      if (time < 1) return;
      share = late / frames;
      onlyQuick = share <= 0.2 && quick && skips > frames * 0.2 && level() < FINE;
      time = 0; frames = 0; late = 0; skips = 0;
      if (share > 0.2 || onlyQuick) costs = [];
    },
  };
}

/** モニターの更新の間隔 (ms) を、読みこみのあいだに調べる。stop() で答えが出る */
export function watchPeriod() {
  const gaps = [];
  let last = 0;
  let id = requestAnimationFrame(function tick(now) {
    if (last) gaps.push(now - last);
    last = now;
    id = requestAnimationFrame(tick);
  });
  return function stop() {
    cancelAnimationFrame(id);
    if (gaps.length < 8) return 1000 / 60;
    return gaps.sort((a, b) => a - b)[Math.floor(gaps.length / 5)]; // 読みこみで のびたコマが混ざるので、短いほうから見る
  };
}
