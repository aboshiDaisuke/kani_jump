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
