import test from 'node:test';
import assert from 'node:assert/strict';
import { createPacer, calmEvery } from '../src/pace.js';

const near = (a, b, d, text) => assert.ok(Math.abs(a - b) <= d, `${text ?? ''} ${a} ≠ ${b}`);
/** 決まった並びの、でたらめな数 (-1〜1) */
const wobble = (seed = 1) => () => ((seed = (seed * 16807) % 2147483647) / 2147483647) * 2 - 1;

/** hz のモニターを n 回更新する。jitter = 時刻のゆれ (ms)、miss(i) = その更新に間に合わないか */
function monitor(pacer, { hz = 60, n = 600, jitter = 0, miss = () => false, from = 1000 }) {
  const noise = wobble(7);
  const steps = [];
  let now = from;
  for (let i = 0; i < n; i++) {
    now = from + (i * 1000) / hz;
    if (miss(i)) continue;
    const dt = pacer.next(now + noise() * jitter);
    if (dt !== null) steps.push(dt * 1000);
  }
  return { steps, now };
}
const spread = (a) => Math.max(...a) - Math.min(...a);

test('時計がゆれても、進む量はほぼ同じにならす', () => {
  for (const hz of [60, 100, 120, 144]) {
    const { steps } = monitor(createPacer({ period: 1000 / hz }), { hz, jitter: hz > 60 ? 1.2 : 3 });
    assert.ok(spread(steps) < 1000 / hz / 10, `${hz}Hz ${spread(steps)}`);
  }
});

test('ならしても、本当の時間からずれていかない (曲と合う)', () => {
  for (const period of [16, 16.667, 17.2]) { // 読みこみ中に測った間隔が、少しちがっていても
    const { steps } = monitor(createPacer({ period }), { hz: 60, n: 3600, jitter: 2 });
    near(steps.reduce((a, b) => a + b, 0), 3598 * (1000 / 60), 25, `${period}`);
  }
});

test('1 コマおくれたら、ちょうど 2 コマぶん進む', () => {
  const { steps } = monitor(createPacer({ period: 1000 / 60 }), { miss: (i) => i % 50 === 25 });
  assert.ok(steps.every((s) => Math.abs(s - 1000 / 60) < 0.5 || Math.abs(s - 2000 / 60) < 0.5));
});

test('2 回に 1 回にすると、144Hz では 72 コマで、間隔はそろう', () => {
  const { steps } = monitor(createPacer({ period: 1000 / 144, every: 2 }), { hz: 144, n: 1440, jitter: 0.8 });
  near(steps.length, 720, 3);
  assert.ok(spread(steps) < 1, `${spread(steps)}`);
});

test('スマホは約 60 コマにおさえる。60Hz と 90Hz は、そのまま', () => {
  assert.deepEqual([60, 90, 120, 144].map((hz) => calmEvery(1000 / hz)), [1, 1, 2, 2]);
  assert.equal(calmEvery(16.55), 1);
  assert.equal(calmEvery(8.4), 2);
});

test('窓を別の速さのモニターへ動かしたら、合わせ直す', () => {
  for (const [a, b] of [[60, 144], [144, 60], [60, 100], [100, 60]]) {
    const pacer = createPacer({ period: 1000 / a });
    const { now } = monitor(pacer, { hz: a });
    monitor(pacer, { hz: b, from: now + 1000 / b, jitter: 0.3 });
    near(pacer.period, 1000 / b, 0.2, `${a}→${b}`);
  }
});

test('絵が間に合わず半分のコマになっても、モニターが遅くなったとは思わない', () => {
  const pacer = createPacer({ period: 1000 / 60 });
  monitor(pacer, { miss: (i) => i % 2 === 1 });
  near(pacer.period, 1000 / 60, 0.1);
});

test('別のタブから戻ったときは、飛ばずにつづきから', () => {
  const pacer = createPacer({ period: 1000 / 60 });
  const { now } = monitor(pacer, { n: 60 });
  near(pacer.next(now + 60000) * 1000, 1000 / 60, 0.1);
});

test('更新の間隔が決まっていないモニターでは、本当の時間のまま進める', () => {
  const pacer = createPacer({ period: 1000 / 60 });
  let now = 0;
  let last = 0;
  for (let i = 0; i < 300; i++) {
    now += i % 2 ? 24 : 21;
    last = pacer.next(now);
  }
  near(last * 1000, 24, 0.01);
});

test('時計が大きくゆれても、毎回描くときは 1 回も飛ばさない (WebKit で記録した 60Hz の間隔)', () => {
  const gaps = [19, 21, 7, 18, 21, 22, 8, 17, 17, 13, 17, 19, 17, 15, 18, 15, 18, 17, 17, 17, 17, 19, 17, 26, 18, 21, 15, 24, 8, 18, 23, 18, 8, 18, 18, 16, 15, 19, 13, 22, 13, 22, 9, 27, 7, 18, 23, 19, 8, 17, 23, 20, 7, 10, 10, 28, 19, 19, 14, 23, 10, 26, 12, 11, 18, 17, 17, 16, 17, 16, 17, 19, 14, 18, 17, 18, 14, 18, 13, 22, 14, 22, 11, 21, 12, 17, 15, 19, 16, 17, 15, 18, 17, 17, 15, 17, 16, 18, 17, 17, 19, 19, 17, 14, 12, 17, 18, 17, 17, 17, 17, 17, 16, 17, 16, 17, 18, 19, 10, 29];
  const pacer = createPacer({ period: 1000 / 60 });
  let now = 0;
  pacer.next(now);
  const steps = gaps.map((gap) => pacer.next(now += gap));
  assert.equal(steps.filter((dt) => dt === null).length, 0);
  assert.ok(Math.abs(steps.reduce((a, b) => a + b, 0) - now / 1000) < 0.03); // 本当の時間からも ずれない
});
