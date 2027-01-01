import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createInput } from '../src/input.js';

function setup(t) {
  const win = Object.assign(new EventTarget(), { innerWidth: 390, innerHeight: 844 });
  globalThis.window = win;
  globalThis.document = { activeElement: null };
  t.after(() => { delete globalThis.window; delete globalThis.document; });
  const canvas = new EventTarget();
  const actions = [];
  const input = createInput({ canvas, buttons: [], mode: () => 'play', onAction: (a) => actions.push(a) });
  const pointer = (type, x, y) => canvas.dispatchEvent(Object.assign(new Event(type), { pointerType: 'touch', pointerId: 1, clientX: x, clientY: y }));
  const key = (type, key) => win.dispatchEvent(Object.assign(new Event(type), { key }));
  return { actions, input, pointer, key };
}

test('スマホ: 指を離したときに初めて移動が届いても、スワイプをタップと取り違えない', (t) => {
  const { actions, pointer } = setup(t);
  for (const [x, y] of [[90, 400], [320, 400], [205, 500], [205, 300], [206, 401]]) {
    pointer('pointerdown', 205, 400);
    pointer('pointerup', x, y);
  }
  assert.deepEqual(actions, ['left', 'right', 'down', 'jump', 'jump']);
});

test('スマホ: スワイプは1回だけ数え、途中で中断されたタップは無視する', (t) => {
  const { actions, pointer } = setup(t);
  pointer('pointerdown', 200, 400);
  pointer('pointermove', 240, 400);
  pointer('pointerup', 310, 400);
  pointer('pointerdown', 200, 400);
  pointer('pointercancel', 100, 400);
  assert.deepEqual(actions, ['right']);
});

test('スマホ: 指を離さず切り返したら、折り返した位置から反対向きの動きを数える', (t) => {
  const { actions, pointer } = setup(t);
  pointer('pointerdown', 205, 480);
  pointer('pointermove', 170, 480);
  pointer('pointermove', 140, 480);
  pointer('pointermove', 190, 480);
  assert.deepEqual(actions, ['left', 'right']);
  pointer('pointerup', 220, 480);
  assert.deepEqual(actions, ['left', 'right']);
});

test('スマホ: 戻る途中の移動が届かなくても、指を離した位置までの切り返しを拾う', (t) => {
  const { actions, pointer } = setup(t);
  pointer('pointerdown', 150, 480);
  pointer('pointermove', 200, 480);
  pointer('pointerup', 150, 480);
  assert.deepEqual(actions, ['right', 'left']);
});

test('スマホ: 小刻みに戻すときも切り返しに必要な距離を超えたときだけ動く', (t) => {
  const { actions, pointer } = setup(t);
  pointer('pointerdown', 200, 480);
  for (const x of [160, 130, 134, 138, 148, 153]) pointer('pointermove', x, 480);
  assert.deepEqual(actions, ['left']);
  pointer('pointerup', 154, 480);
  assert.deepEqual(actions, ['left', 'right']);
});

test('PC: 同じ操作のキーを2つ押して片方だけ離しても、押し続けている方は効く', (t) => {
  const { input, key } = setup(t);
  key('keydown', 'ArrowUp');
  key('keydown', ' ');
  key('keyup', ' ');
  assert.equal(input.hold, true);
  key('keyup', 'ArrowUp');
  assert.equal(input.hold, false);
  key('keydown', 'ArrowLeft');
  key('keydown', 'A');
  key('keyup', 'a');
  assert.equal(input.dir, -1);
  input.clear();
  assert.equal(input.dir, 0);
});
