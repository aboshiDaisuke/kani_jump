import test from 'node:test';
import assert from 'node:assert/strict';
import { keepFresh } from '../src/update.js';

/** ブラウザの代わり。SKIP_WAITING を受けとると、新しい版に切り替わる */
async function open({ controller = {}, idle = true, waiting = true } = {}) {
  const workers = new EventTarget();
  const registration = new EventTarget();
  const page = { idle, reloads: 0, workers, registration };
  const worker = { postMessage: ({ type }) => { if (type === 'SKIP_WAITING') { registration.waiting = null; workers.dispatchEvent(new Event('controllerchange')); } } };
  registration.waiting = waiting ? worker : null;
  Object.assign(workers, { controller, register: async () => registration });
  page.arrive = () => {
    registration.installing = new EventTarget();
    registration.dispatchEvent(new Event('updatefound'));
    registration.waiting = worker;
    registration.installing.dispatchEvent(new Event('statechange'));
  };
  page.settle = keepFresh({ workers, isIdle: () => page.idle, reload: () => { page.reloads++; } });
  await new Promise((r) => setTimeout(r));
  return page;
}

test('待っている新しい版に、タイトルで 1 回だけ切り替える', async () => {
  const page = await open();
  assert.equal(page.reloads, 1);
  page.settle();
  assert.equal(page.reloads, 1);
});

test('開いたあとに届いた版にも切り替える', async () => {
  const page = await open({ waiting: false });
  assert.equal(page.reloads, 0);
  page.arrive();
  assert.equal(page.reloads, 1);
});

test('遊んでいるあいだは開き直さず、タイトルにもどってから切り替える', async () => {
  const page = await open({ idle: false });
  assert.equal(page.reloads, 0);
  page.idle = true;
  page.settle();
  assert.equal(page.reloads, 1);
});

test('ほかのタブが切り替えたときも、遊び終わってから開き直す', async () => {
  const page = await open({ idle: false, waiting: false });
  page.workers.dispatchEvent(new Event('controllerchange'));
  assert.equal(page.reloads, 0);
  page.idle = true;
  page.settle();
  assert.equal(page.reloads, 1);
});

test('はじめて開いたときと、対応していないブラウザでは、開き直さない', async () => {
  const page = await open({ controller: null, waiting: false });
  page.workers.dispatchEvent(new Event('controllerchange'));
  assert.equal(page.reloads, 0);
  assert.doesNotThrow(keepFresh({ workers: undefined }));
});

test('初回登録のあと、同じタブで新しい版が届いたらタイトルで一度だけ開き直す', async () => {
  for (const idle of [true, false]) {
    const page = await open({ controller: null, waiting: false, idle });
    page.workers.controller = {};
    page.workers.dispatchEvent(new Event('controllerchange'));
    assert.equal(page.reloads, 0);
    page.arrive();
    assert.equal(page.reloads, idle ? 1 : 0);
    page.idle = true;
    page.settle();
    page.settle();
    assert.equal(page.reloads, 1);
    assert.equal(page.registration.waiting, null);
  }
});

test('初回登録のあと、別のタブで更新してもプレイ中は待つ', async () => {
  const page = await open({ controller: null, waiting: false, idle: false });
  page.workers.dispatchEvent(new Event('controllerchange'));
  page.workers.dispatchEvent(new Event('controllerchange'));
  assert.equal(page.reloads, 0);
  page.idle = true;
  page.settle();
  assert.equal(page.reloads, 1);
});

test('タイトル復帰時に新しい版を探す。確認中や短時間の復帰では二重に通信しない', async (t) => {
  let now = 0;
  t.mock.method(Date, 'now', () => now);
  const page = await open({ waiting: false });
  let checks = 0;
  let finish;
  page.registration.update = () => {
    checks++;
    return new Promise((resolve) => { finish = resolve; });
  };
  const pending = page.settle();
  assert.equal(checks, 1);
  now += 60_000;
  page.settle();
  assert.equal(checks, 1);
  finish();
  await pending;
  page.registration.update = async () => { checks++; };
  await page.settle();
  await page.settle();
  assert.equal(checks, 2);
  now += 60_000;
  page.registration.installing = new EventTarget();
  await page.settle();
  assert.equal(checks, 2);
});

test('確認中にスタートしたら、取得した版への切り替えはタイトルに戻ってから', async () => {
  const page = await open({ waiting: false });
  let checks = 0;
  page.registration.update = async () => {
    checks++;
    await Promise.resolve();
    page.arrive();
  };
  const pending = page.settle();
  page.idle = false;
  await pending;
  await page.settle();
  assert.equal(page.reloads, 0);
  assert.ok(page.registration.waiting);
  page.idle = true;
  await page.settle();
  await page.settle();
  assert.equal(checks, 1);
  assert.equal(page.reloads, 1);
});

test('通信できないときは登録と更新の失敗を受け止め、次の復帰でやり直す', async (t) => {
  let now = 0;
  t.mock.method(Date, 'now', () => now);
  const workers = new EventTarget();
  const registration = new EventTarget();
  let attempts = 0;
  let updates = 0;
  workers.controller = {};
  workers.register = async () => {
    if (++attempts === 1) throw new Error('登録失敗');
    return registration;
  };
  registration.update = async () => {
    if (++updates === 1) throw new Error('確認失敗');
  };
  const settle = keepFresh({ workers, isIdle: () => true, reload: assert.fail });
  await new Promise((resolve) => setImmediate(resolve));
  await settle();
  assert.equal(attempts, 1);
  now += 60_000;
  await settle();
  assert.equal(attempts, 2);
  await settle();
  await settle();
  assert.equal(updates, 1);
  now += 60_000;
  await settle();
  assert.equal(updates, 2);
});
