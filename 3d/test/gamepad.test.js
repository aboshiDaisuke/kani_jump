import test from 'node:test';
import assert from 'node:assert/strict';
import { createGamepad } from '../src/gamepad.js';

const XBOX = 'Xbox Wireless Controller (STANDARD GAMEPAD Vendor: 045e Product: 0b13)';
const SWITCH = 'Pro Controller (STANDARD GAMEPAD Vendor: 057e Product: 2009)';

function setup(id = XBOX) {
  const device = { index: 0, id, connected: true, axes: [0, 0, 0, 0], buttons: Array.from({ length: 17 }, () => ({ pressed: false, value: 0 })) };
  const log = [];
  let time = 0;
  let list = [null, device];
  const pad = createGamepad({ read: () => list, onPress: (name, again) => log.push(again ? `${name}*` : name), onLost: () => log.push('lost') });
  const step = (active) => { pad.poll((time += 16), active); return log.splice(0); };
  return {
    pad, step,
    button(i, on = true) { device.buttons[i] = { pressed: on, value: +on }; return step(); },
    stick(x, y) { device.axes = [x, y, 0, 0]; return step(); },
    unplug() { list = [null, null]; return step(); },
    device,
  };
}

test('ボタンは、押した瞬間に 1 回だけ。押している間は hold', () => {
  const p = setup();
  assert.deepEqual(p.button(0), ['ok']);
  assert.deepEqual(p.step(), []);
  assert.equal(p.pad.hold, true);
  assert.deepEqual(p.button(3), ['other']);
  assert.deepEqual(p.button(2), ['other'], '同じ役目の となりのボタンも、押したら 1 回');
  for (const i of [0, 2, 3]) p.button(i, false);
  assert.equal(p.pad.hold, false);
});

test('けっていと もどるは、任天堂の物だけ 逆', () => {
  assert.deepEqual([setup(XBOX).button(0), setup(XBOX).button(1)], [['ok'], ['back']]);
  assert.deepEqual([setup(SWITCH).button(1), setup(SWITCH).button(0)], [['ok'], ['back']]);
});

test('スティックは、1 回倒すと 1 回。ふるえ・ななめ・少しのずれでは動かない', () => {
  const p = setup();
  assert.deepEqual(p.stick(0.2, -0.1), [], '手をはなしたときの ずれ');
  assert.deepEqual(p.stick(-0.9, 0.1), ['left']);
  assert.deepEqual(p.stick(-0.5, 0.1), []);
  assert.deepEqual(p.stick(-0.9, 0.1), [], '半分もどしただけでは、もう 1 回にならない');
  assert.deepEqual(p.stick(-0.68, 0.72), [], 'ななめにずれても、下にはならない');
  assert.deepEqual(p.stick(0, 0), []);
  assert.deepEqual(p.stick(0.1, 1), ['down']);
});

test('倒しつづけると、くり返しと分かる形で届く', () => {
  const p = setup();
  p.stick(1, 0);
  const more = Array.from({ length: 50 }, () => p.step()).flat();
  assert.ok(more.length >= 2 && more.length <= 4, `${more.length} 回`);
  assert.ok(more.every((n) => n === 'right*'));
});

test('ほかの窓を見ている間は動かない。戻ったとき、押したままの物は数えない', () => {
  const p = setup();
  p.device.buttons[0] = { pressed: true, value: 1 };
  assert.deepEqual(p.step(false), []);
  assert.deepEqual(p.step(true), []);
  assert.equal(p.pad.hold, false);
});

test('使っていた物が外れたら 1 回だけ知らせる', () => {
  const p = setup();
  p.button(9);
  assert.deepEqual(p.unplug(), ['lost']);
  assert.deepEqual(p.step(), []);
});
