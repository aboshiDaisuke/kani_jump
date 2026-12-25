import test from 'node:test';
import assert from 'node:assert/strict';
import { LEVELS, LOW, ratioOf, lowerFrom, createAuto } from '../src/quality.js';

const SCREENS = {
  note: { width: 1366, height: 768, dpr: 1 },
  fullHd: { width: 1920, height: 950, dpr: 1 },
  fourK: { width: 2560, height: 1300, dpr: 1.5 },
  phone: { width: 390, height: 844, dpr: 3 },
};
const points = (i, s) => ratioOf(i, s) ** 2 * s.width * s.height;

/**
 * 架空のパソコン。msPerM = 100 万点あたりの ms、fixed = 点の数によらない ms、hz = モニターの更新、
 * page = ブラウザがページを重ね合わせる ms (measure では見えない)、busy = ほかのアプリのせいでおくれるコマの割合
 */
function computer({ screen, msPerM, fixed = 1, hz = 60, level = 0, page = 1, busy = 0 }) {
  const pc = { level, ms: msPerM, moves: [] };
  const cost = () => fixed + (points(pc.level, screen) / 1e6) * pc.ms * (LEVELS[pc.level].quality === 'low' ? 0.8 : 1);
  const auto = createAuto({ level: () => pc.level, screen: () => screen, measure: cost, period: 1000 / hz, setLevel: (n) => { pc.moves.push(n); pc.level = n; } });
  auto.tune();
  pc.fps = () => hz / Math.max(1, Math.ceil(((cost() + page) * hz) / 1000)); // モニターの更新を待つので、間に合わないと半分、3 分の 1 と落ちる
  let n = 0;
  pc.run = (seconds) => {
    for (let t = 0; t < seconds;) {
      const dt = (1 / pc.fps()) * ((n++ * 0.618) % 1 < busy ? 2 : 1);
      t += dt;
      if (auto.probing) auto.probed(cost());
      else auto.watch(Math.min(0.1, dt));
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
  const pc = computer({ screen: SCREENS.note, msPerM: 90, fixed: 30 }).run(60);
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

test('144Hz のモニターでは、60fps 出ていても、材質を変えない段までは下げて なめらかさをとる', () => {
  const pc = computer({ screen: SCREENS.fourK, msPerM: 2.6, hz: 144, page: 0.5 });
  assert.equal(pc.fps(), 72);
  assert.equal(pc.run(4).fps(), 144);
  assert.equal(computer({ screen: SCREENS.fourK, msPerM: 5, hz: 144 }).run(60).level, 2);
});

test('「かるい」から始めても、足りなければさらに下がる', () => {
  const pc = computer({ screen: SCREENS.note, msPerM: 22, fixed: 2, level: LOW });
  assert.ok(pc.level > LOW);
  assert.equal(pc.run(2).fps(), 60);
});

test('下げる先は必ず今より軽く、小さい画面でも半分以下まで下げられる', () => {
  for (const [name, screen] of Object.entries(SCREENS)) {
    for (let i = 0, next; (next = lowerFrom(i, 0.9, screen)) !== i; i = next) {
      assert.ok(points(next, screen) < points(i, screen) * 0.97 || LEVELS[next].quality !== LEVELS[i].quality, `${name} ${i}→${next}`);
    }
    assert.ok(points(lowerFrom(0, 0, screen), screen) < points(0, screen) * 0.5, name);
  }
});
