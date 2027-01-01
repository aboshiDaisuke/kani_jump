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
  { quality: 'lite', ratio: 1.3, pixels: 1.4e6 }, // 影の絵をやめ、光の計算を軽くする (world/lite.js)
  { quality: 'lite', ratio: 1, pixels: 0.9e6 },
  { quality: 'lite', ratio: 0.8, pixels: 0.6e6, min: 0.3e6 },
  { quality: 'lite', ratio: 0.65, pixels: 0.4e6, min: 0.3e6 },
  { quality: 'lite', ratio: 0.5, pixels: 0.24e6, min: 0.19e6 }, // 通常の下限でも 30fps に届かないときだけ
];
const NORMAL_LIMIT = LEVELS.length - 2;
export const LOW = 3; // 設定で「かるい」を選んだときの、はじめの段
const FIRST = { high: 0, low: LOW, lite: 5 }; // その材質の、いちばん上の段

const COST = { high: 1, low: 0.9, lite: 0.45 }; // 同じ点の数のときの重さ (測った値)
const FRAME = 1000 / 60;
// 1 コマに使える時間 (60fps なら 16.7ms) に対する割合
const UNSURE = 1.3; // 読みこむ前の見立ては粗いので、これだけ重く出ても、まだ軽い材質には決めない
const TARGET = 0.78; // 段を選ぶとき、ねらう重さ。残りは、ブラウザがページを重ね合わせるぶん
const START = 1.08; // はじめに測って、これより重ければ下げる (描き終わりを待って測るので少し長めに出る。きわどいときは遊びながら決める)
const LIGHT = 0.54; // これより軽いのにおくれるなら、絵のせいとは限らない
const FINE = 2; // 60fps は出ているが、144Hz などのモニターの速さには足りないとき、下げてよい段の下限 (材質は high のまま)
const PROBES = 3; // 段を下げる前に、重さを測るコマの数
const TRIALS = 2; // 絵は軽いのにおくれるとき、ためしに下げる回数
const RECHECK = [5, 10, 20, 40, 60]; // 絵のせいではなかったとき、次に見るまでの秒数。続くほど、間をあける
const MANY = 0.2; // 1 秒のうち、これだけのコマがおくれたら、すぐ手を打つ
const SOME = 0.04; // これだけなら、2 秒続いたとき (たまの 1 コマは、絵のせいとは限らない)
const EVEN_QUICK = 21; // 60Hz より速いモニターで、そろえて間引いてよい間隔 (ms)。約 50fps まで
const EVEN_SLOW = 34; // もう軽くできないとき、そろえて間引く間隔。30fps まで
const RETURN = 15; // 間引いたあと、戻せるか見るまでの秒数

/** 段 i のとき、1px をいくつの点で描くか */
export function ratioOf(i, { width, height, dpr }) {
  const { ratio, pixels, min = 0 } = LEVELS[i];
  const area = width * height;
  return Math.min(dpr, Math.max(Math.min(ratio, Math.sqrt(pixels / area)), Math.sqrt(min / area)));
}

/** 段 i の重さの目安 (点の数) */
function load(i, screen) {
  return ratioOf(i, screen) ** 2 * screen.width * screen.height * COST[LEVELS[i].quality];
}

/**
 * 読みこむ前の、おおまかな見立て (power.js の測定) から、どの材質で始めるか。
 * 材質を作り直すと何秒も止まるので、明らかに弱いときは、はじめから軽い材質で用意する。きわどいときは high にして、本当の絵で測って決める
 * fullMs = いちばんきれいな絵 100 万点と、点の数によらないぶんの ms
 */
export function firstLevel({ perM, fixed }, screen) {
  const ms = (i) => fixed * COST[LEVELS[i].quality] + (load(i, screen) / 1e6) * perM;
  if (ms(FINE) < FRAME * UNSURE) return FIRST.high;
  return ms(LOW + 1) < FRAME * UNSURE ? FIRST.low : FIRST.lite;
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
 * 自動画質。1 秒ごとに見て、おくれたコマが続けば、絵の重さを測って合う段まで下げる。上げることはない。
 * 下げても間に合わないときは、2 回に 1 回など、そろえて描く (pace.js の every)。ばらばらに おくれるより、ずっとなめらかに見える
 *
 * api: { level(), screen(), setLevel(段), measure() → 1 コマの ms (描き終わるまで待つ), pace: { period, every },
 *        gpu() → 待たずに測れた 1 コマの ms (測れない機種では null) }
 */
export function createAuto({ level, screen, setLevel, measure, pace, gpu = () => null }) {
  const base = pace.every;
  const step = () => pace.period * pace.every; // ねらっているコマの間隔
  const budget = () => Math.max(FRAME, step()); // 30Hz のモニターや省電力なら、30fps でおくれていない
  let time; let frames; let late; let skips; let costs = null;
  let mode = 'slow'; // 何のために測っているか。'slow' = 60fps に足りない、'quick' = モニターの速さにだけ足りない、'back' = 間引きをやめられるか
  let share = 0; // 直前の 1 秒で、おくれたコマの割合
  let below30 = false;
  let strikes = 0; // 続けて少しおくれた秒数
  let trials = 0;
  let before = Infinity; // ためしに下げたときの share
  let calls = 0; // 絵のせいではなかった回数
  let evened = 0; // 間引いた回数
  let backAt = Infinity; // 間引いてから、戻せるか見るまでの残り秒数
  const rest = (seconds = 0.4) => { time = -seconds; frames = 0; late = 0; skips = 0; costs = null; }; // 切りかえ直後は数えない
  rest();

  function leave() { // 絵のせいではない。しばらく見ない
    rest(RECHECK[Math.min(calls, RECHECK.length - 1)]);
    calls += 1;
  }

  /** 1 回ぶん多く間引いても、limit ms におさまるなら、そうする */
  function even(limit) {
    if (pace.period * (pace.every + 1) > limit) return false;
    pace.every += 1;
    backAt = RETURN * 2 ** evened;
    evened += 1;
    rest();
    return true;
  }

  function lower(rate, floor = NORMAL_LIMIT) {
    const next = lowerFrom(level(), rate, screen(), floor);
    if (next === level()) return false;
    setLevel(next);
    calls = 0;
    rest();
    return true;
  }

  function judge(cost) {
    costs = null;
    if (mode === 'back') {
      backAt = RETURN * 2 ** evened;
      if (cost < pace.period * (pace.every - 1) * 0.7) {
        pace.every -= 1;
        if (pace.every === base) backAt = Infinity;
      }
      rest();
    } else if (mode === 'quick') {
      if (cost < step() * LIGHT) leave();
      else if (!lower((step() * TARGET) / cost, FINE) && !even(EVEN_QUICK) && !lower((step() * TARGET) / cost)) leave();
    } else if (cost >= budget() * LIGHT) {
      if (lower((budget() * TARGET) / cost)) return;
      // 30fps で安定する端末や、描画以外が重いときには最後の段を使わない
      if (below30 && cost >= 2 * FRAME * TARGET && lower(1, LEVELS.length - 1)) return;
      if (!even(EVEN_SLOW)) leave();
    } else if (trials < TRIALS && share < before * 0.7) { // 4K の重ね合わせで いっぱいなのかもしれない。下げて楽になるなら続ける
      trials += 1;
      before = share;
      if (!lower(share > 0.8 ? 0.5 : 1)) leave(); // ほとんどのコマがおくれるなら、大きく
    } else leave(); // 下げても変わらなかった。ほかのアプリなどのせい
  }

  function ask(why) {
    mode = why;
    strikes = 0;
    const known = gpu();
    if (known === null) costs = []; // 次の何コマかで、描き終わりを待って測る
    else judge(known);
  }

  return {
    rest,

    /** 遊びはじめる前に測って、合う段まで下げておく */
    tune() {
      trials = 0;
      before = Infinity;
      calls = 0;
      for (;;) {
        const cost = measure();
        if (cost > budget() * START && lower((budget() * TARGET) / cost)) continue;
        // もう軽くできないのに間に合わない。または、速いモニターに足りない
        if (cost > budget() * START) even(EVEN_SLOW);
        else if (cost > step() * START && (lower((step() * TARGET) / cost, FINE) || even(EVEN_QUICK))) continue;
        break;
      }
      rest();
    },

    /** このコマで重さを測るか。測ったら probed へ */
    get probing() { return !!costs; },
    probed(cost) {
      costs.push(cost);
      if (costs.length >= PROBES) judge(Math.min(...costs));
    },

    /** ms = 前に描いてから、本当にたった時間 */
    watch(ms) {
      if (costs) return;
      time += ms / 1000;
      backAt -= ms / 1000;
      if (time < 0) return;
      frames += 1;
      if (ms > budget() * 1.2) late += 1;
      if (ms > step() + pace.period * 0.5) skips += 1;
      if (time < 1) return;
      // 時計がゆれて間隔がのびても、つぎがその分ちぢむなら、コマは落ちていない (WebKit)。本当に足りないコマの数より多くは数えない
      const lost = (interval) => Math.max(0, Math.round((time * 1000) / interval) - frames);
      late = Math.min(late, lost(budget()));
      skips = Math.min(skips, lost(step()));
      share = late / frames;
      below30 = time * 1000 > frames * EVEN_SLOW;
      const quick = share <= SOME && skips / frames > SOME;
      const some = share > SOME || quick;
      strikes = some ? strikes + 1 : 0;
      const act = share > MANY || skips / frames > MANY || strikes >= 2;
      time = 0; frames = 0; late = 0; skips = 0;
      if (act) ask(quick ? 'quick' : 'slow');
      else if (!some && pace.every > base && backAt < 0) ask('back');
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
    return periodOf(gaps);
  };
}

/** コマの間隔の記録から、モニターの更新の間隔 (ms) */
export function periodOf(gaps) {
  if (gaps.length < 8) return 1000 / 60;
  const means = gaps.slice(3).map((_, i) => (gaps[i] + gaps[i + 1] + gaps[i + 2] + gaps[i + 3]) / 4); // 時計のゆれを ならす
  return means.sort((a, b) => a - b)[Math.floor(means.length / 5)]; // 読みこみで のびたコマが混ざるので、短いほうから見る
}
