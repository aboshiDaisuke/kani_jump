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
  const pressed = new Set();
  const jump = Object.assign(new EventTarget(), {
    dataset: { act: 'jump' },
    classList: { add: (name) => pressed.add(name), remove: (name) => pressed.delete(name) },
  });
  let mode = 'play';
  const input = createInput({ canvas, buttons: [jump], mode: () => mode, onAction: (a) => actions.push(a) });
  const pointer = (type, x, y, time = 0) => {
    const e = Object.assign(new Event(type), { pointerType: 'touch', pointerId: 1, clientX: x, clientY: y });
    canvas.dispatchEvent(Object.defineProperty(e, 'timeStamp', { value: time }));
  };
  const button = (type, pointerId, props) => jump.dispatchEvent(Object.assign(new Event(type), { pointerType: 'touch', pointerId }, props));
  const key = (type, key) => win.dispatchEvent(Object.assign(new Event(type), { key }));
  return { actions, input, pointer, key, button, pressed, setMode: (name) => { mode = name; } };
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

test('スマホ: 指を離さず直角に曲げると、左右から上下、上下から左右に切り替わる', (t) => {
  const { actions, input, pointer } = setup(t);
  pointer('pointerdown', 200, 480);
  pointer('pointermove', 150, 480);
  pointer('pointermove', 125, 480);
  pointer('pointermove', 125, 430);
  assert.equal(input.hold, true);
  pointer('pointermove', 125, 380);
  pointer('pointermove', 137, 379);
  pointer('pointermove', 150, 378);
  assert.equal(input.hold, false);
  pointer('pointerup', 150, 420);
  assert.deepEqual(actions, ['left', 'jump', 'right', 'down']);
});

test('スマホ: 斜めにスワイプしたときや途中で指が少しぶれたときは1回だけ動く', (t) => {
  const { actions, pointer } = setup(t);
  pointer('pointerdown', 90, 400);
  for (const x of [120, 150, 180, 180, 210]) pointer('pointermove', x, x + 300);
  pointer('pointerup', 240, 540);
  pointer('pointerdown', 100, 400);
  for (const x of [160, 150, 155, 165]) pointer('pointermove', x, 400);
  pointer('pointerup', 210, 400);
  assert.deepEqual(actions, ['right', 'right']);
});

test('スマホ: いったん止めたあとは同じ向きにも続けて動ける', (t) => {
  const { actions, pointer } = setup(t);
  pointer('pointerdown', 120, 400);
  pointer('pointermove', 160, 400, 15);
  pointer('pointermove', 200, 400, 30);
  pointer('pointermove', 240, 400, 180);
  pointer('pointerup', 280, 400, 195);
  assert.deepEqual(actions, ['right', 'right']);
});

test('スマホ: 確認画面の裏まで指を動かしても操作が残らない', (t) => {
  const { actions, input, pointer, setMode } = setup(t);
  pointer('pointerdown', 200, 400);
  setMode(null);
  pointer('pointermove', 200, 350);
  assert.equal(input.hold, false);
  setMode('play');
  pointer('pointerup', 200, 350);
  assert.deepEqual(actions, []);
});

test('スマホ: 2本の指でジャンプしたあと、片方だけ離しても滑空を続ける', (t) => {
  const { actions, input, button, pressed } = setup(t);
  for (const type of ['pointerup', 'pointercancel', 'pointerleave', 'lostpointercapture']) {
    button('pointerdown', 1);
    button('pointerdown', 2);
    button(type, 2);
    button('pointerleave', 2);
    assert.equal(input.hold, true, type);
    assert.equal(pressed.has('pressed'), true);
    button(type, 1);
    assert.equal(input.hold, false);
    assert.equal(pressed.has('pressed'), false);
    assert.deepEqual(actions.splice(0), ['jump', 'jump']);
  }
});

test('中断して復帰したときにボタンやタップの入力が残らず、また押せる', (t) => {
  const { actions, input, button, pressed, pointer, setMode } = setup(t);
  pointer('pointerdown', 100, 100);
  pointer('lostpointercapture', 100, 100);
  pointer('pointerup', 100, 100);
  button('pointerdown', 2, { pointerType: 'mouse', button: 2 });
  setMode(null);
  button('pointerdown', 2);
  assert.equal(input.hold, false);
  assert.deepEqual(actions, []);
  setMode('play');
  button('pointerdown', 2);
  pointer('pointerdown', 100, 100);
  window.dispatchEvent(new Event('blur'));
  assert.equal(input.hold, false);
  assert.equal(pressed.has('pressed'), false);
  pointer('pointerup', 140, 100);
  button('pointerdown', 3);
  button('pointerup', 2);
  assert.equal(input.hold, true);
  input.clear();
  assert.equal(input.hold, false);
  assert.deepEqual(actions, ['jump', 'jump']);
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
