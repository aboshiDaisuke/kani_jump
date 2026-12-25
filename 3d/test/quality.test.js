import test from 'node:test';
import assert from 'node:assert/strict';
import { LEVELS, LOW, ratioOf, lowerFrom, firstLevel, createAuto } from '../src/quality.js';

const SCREENS = {
  note: { width: 1366, height: 768, dpr: 1 },
  fullHd: { width: 1920, height: 950, dpr: 1 },
  fourK: { width: 2560, height: 1300, dpr: 1.5 },
  phone: { width: 390, height: 844, dpr: 3 },
};
const points = (i, s) => ratioOf(i, s) ** 2 * s.width * s.height;

/**
 * 架空のパソコン。msPerM = 100 万点あたりの ms、fixed = 点の数によらない ms、hz = モニターの更新、
 * page = ブラウザがページを重ね合わせる ms (measure では見えない)、busy = ほかのアプリのせいでおくれるコマの割合、
 * timer = 絵を止めずに重さを測れるか (Chrome は測れる。iPhone は測れない)
 */
function computer({ screen, msPerM, fixed = 1, hz = 60, level = 0, page = 1, busy = 0, every = 1, timer = false }) {
  const heavy = { high: 1, low: 0.9, lite: 0.45 };
  const pc = { level, ms: msPerM, fixed, busy, moves: [], pace: { period: 1000 / hz, every }, stops: 0 };
  const cost = () => (pc.fixed + (points(pc.level, screen) / 1e6) * pc.ms) * heavy[LEVELS[pc.level].quality];
  const auto = createAuto({
    level: () => pc.level, screen: () => screen, measure: cost, pace: pc.pace,
    gpu: () => (timer ? cost() : null), setLevel: (n) => { pc.moves.push(n); pc.level = n; },
  });
  auto.tune();
  const need = () => Math.max(1, Math.ceil(((cost() + page) * hz) / 1000)); // モニターの更新を待つので、間に合わないと半分、3 分の 1 と落ちる
  pc.fps = () => hz / Math.max(need(), pc.pace.every);
  let n = 0;
  /** seconds 秒動かす。最後の 1 秒のコマの間隔 (ms) を pc.last に残す */
  pc.run = (seconds) => {
    pc.last = [];
    for (let t = 0; t < seconds;) {
      const ms = 1000 / pc.fps() + ((n++ * 0.618) % 1 < pc.busy ? 1000 / hz : 0);
      t += ms / 1000;
      if (t > seconds - 1) pc.last.push(Math.round(ms));
      if (auto.probing) {
        pc.stops += 1;
        auto.probed(cost());
      } else auto.watch(ms);
    }
    return pc;
  };
  return pc;
}

test('速いパソコンは、どの画面でもいちばんきれいな段のまま', () => {
  for (const screen of Object.values(SCREENS)) assert.equal(computer({ screen, msPerM: 3 }).run(30).level, 0);
});

test('弱いパソコンは、合う段から始まり、きわどいときも 2 秒以内に 60fps になる', () => {
  for (const screen of Object.values(SCREENS)) {
    const pc = computer({ screen, msPerM: 18, fixed: 3 });
    assert.ok(pc.fps() >= 30, JSON.stringify(screen));
    assert.equal(pc.run(2).fps(), 60, JSON.stringify(screen));
  }
});

test('途中で重くなったら、2 秒以内に合う段まで下がる', () => {
  const pc = computer({ screen: SCREENS.fourK, msPerM: 3 }).run(5);
  assert.equal(pc.level, 0);
  pc.ms = 14;
  assert.equal(pc.run(2).fps(), 60);
});

test('遅いままでも、重い段へは戻らない', () => {
  const pc = computer({ screen: SCREENS.note, msPerM: 190, fixed: 60 }).run(60);
  assert.equal(pc.level, LEVELS.length - 1);
  assert.deepEqual(pc.moves, [...pc.moves].sort((a, b) => a - b));
});

test('30Hz のモニターや省電力では、絵が原因ではないので下げない', () => {
  assert.equal(computer({ screen: SCREENS.fourK, msPerM: 4, hz: 30 }).run(60).level, 0);
});

test('4K の重ね合わせで いっぱいのパソコンは、絵を軽くして 60fps にする', () => {
  const pc = computer({ screen: SCREENS.fourK, msPerM: 2.3, page: 11 });
  assert.equal(pc.fps(), 30);
  assert.equal(pc.run(6).fps(), 60);
});

test('ほかのアプリのせいでおくれるときは、1 段ためすだけでやめる', () => {
  assert.ok(computer({ screen: SCREENS.fourK, msPerM: 2, busy: 0.4 }).run(120).level <= 1);
});

test('144Hz のモニターでは、材質を変えない段までは下げて、モニターの速さに合わせる', () => {
  const pc = computer({ screen: SCREENS.fourK, msPerM: 2.6, hz: 144, page: 0.5 });
  assert.equal(pc.run(4).fps(), 144);
  assert.ok(pc.level <= 2);
});

test('144Hz に届かないときは、ばらばらにならず 72 コマでそろえる。きれいな材質は手ばなさない', () => {
  const pc = computer({ screen: SCREENS.fourK, msPerM: 5, hz: 144 }).run(10);
  assert.equal(pc.fps(), 72);
  assert.equal(pc.pace.every, 2);
  assert.ok(pc.level <= 2);
});

test('どこまで軽くしても 60fps に届かないパソコンは、30fps でそろえる', () => {
  const pc = computer({ screen: SCREENS.note, msPerM: 60, fixed: 36 }).run(20);
  assert.equal(pc.level, LEVELS.length - 1);
  assert.equal(pc.pace.every, 2);
  assert.deepEqual([...new Set(pc.last)], [33]);
});

test('30fps にそろえたあと、軽くなったら 60fps へ戻る。だめなら、試す間をあけていく', () => {
  const pc = computer({ screen: SCREENS.note, msPerM: 60, fixed: 36 }).run(5);
  assert.equal(pc.pace.every, 2);
  pc.ms = 6;
  pc.fixed = 3;
  assert.equal(pc.run(60).fps(), 60);
  const slow = computer({ screen: SCREENS.note, msPerM: 60, fixed: 36 }).run(300);
  assert.equal(slow.pace.every, 2);
  assert.ok(slow.stops < 40, `${slow.stops}`);
});

test('少しだけ間に合わず、たまに落ちつづけるときも、見のがさない', () => {
  const pc = computer({ screen: SCREENS.fourK, msPerM: 4, timer: true, busy: 0.1 }); // 1 秒に 6 コマ
  assert.ok(pc.run(5).moves.length > 0);
});

test('止めずに測れる機種では、遊んでいる途中で絵を止めない', () => {
  for (const o of [{ msPerM: 18, fixed: 3 }, { msPerM: 3, busy: 0.4 }, { msPerM: 60, fixed: 36 }]) {
    assert.equal(computer({ screen: SCREENS.note, timer: true, ...o }).run(60).stops, 0);
  }
});

test('測れない機種でも、絵のせいでないと分かったら、測る間をあけていく', () => {
  assert.ok(computer({ screen: SCREENS.phone, msPerM: 2, busy: 0.4 }).run(300).stops <= 3 * 10);
});

test('120Hz のスマホは、60 コマのまま落ちなければ何も変えない', () => {
  const pc = computer({ screen: SCREENS.phone, msPerM: 5, hz: 120, every: 2 }).run(60);
  assert.equal(pc.fps(), 60);
  assert.deepEqual(pc.moves, []);
});

test('スマホが熱で遅くなっても、3 秒以内に 60 コマへ戻す', () => {
  const pc = computer({ screen: SCREENS.phone, msPerM: 5, hz: 120, every: 2 }).run(30);
  pc.ms = 16;
  pc.fixed = 6;
  assert.equal(pc.run(3).fps(), 60);
});

test('読みこむ前の見立て: 速い機種はきれいな材質、明らかに弱い機種だけ軽い材質から', () => {
  assert.equal(firstLevel({ perM: 2.5, fixed: 1.5 }, SCREENS.fourK), 0);
  assert.equal(firstLevel({ perM: 7, fixed: 4 }, SCREENS.phone), 0);
  assert.equal(LEVELS[firstLevel({ perM: 25, fixed: 15 }, SCREENS.note)].quality, 'lite');
  assert.equal(LEVELS[firstLevel({ perM: 18, fixed: 7 }, SCREENS.note)].quality, 'low');
});

test('「かるい」から始めても、足りなければさらに下がる', () => {
  const pc = computer({ screen: SCREENS.note, msPerM: 22, fixed: 2, level: LOW });
  assert.ok(pc.level > LOW);
  assert.equal(pc.run(3).fps(), 60);
});

test('下げる先は必ず今より軽く、小さい画面でも半分以下まで下げられる', () => {
  for (const [name, screen] of Object.entries(SCREENS)) {
    for (let i = 0, next; (next = lowerFrom(i, 0.9, screen)) !== i; i = next) {
      assert.ok(points(next, screen) < points(i, screen) * 0.97 || LEVELS[next].quality !== LEVELS[i].quality, `${name} ${i}→${next}`);
    }
    assert.ok(points(lowerFrom(0, 0, screen), screen) < points(0, screen) * 0.5, name);
  }
});
