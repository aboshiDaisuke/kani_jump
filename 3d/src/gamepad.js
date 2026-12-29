// ゲームのコントローラーを、ボタンの名前に直す。毎コマ poll() を呼ぶ。
//
// 名前: 'left' 'right' 'up' 'down' (スティック・十字ボタン) / 'ok' 'back' 'other' (右がわの 4 つの丸ボタン)
//       'l' 'r' (L・R・ZL・ZR) / 'menu' (＋・−・START など)
// 任天堂の物は、右のボタンが「けってい」、下が「もどる」。ほかは逆

const TILT = 0.55; // スティックを これだけ倒したら 1 回
const REST = 0.35; // ここまで戻したら、次の 1 回を受けつける
const REPEAT = { wait: 450, every: 150 }; // 倒しつづけたとき (ms)
const DIRS = ['left', 'right', 'up', 'down'];
const FACES = ['ok', 'back', 'other'];
const ARROWS = { 12: 'up', 13: 'down', 14: 'left', 15: 'right' };

const isNintendo = (id) => /057e|nintendo|joy-?con|pro controller/i.test(id);

function nameOf(i, id) {
  if (i < 2) return (i === 1) === isNintendo(id) ? 'ok' : 'back';
  if (i < 4) return 'other';
  if (i < 8) return i % 2 ? 'r' : 'l';
  return i < 10 ? 'menu' : ARROWS[i];
}

/** スティックの向き。ななめのときは、いまの向きを変えない。was: さっきの向き */
function stickOf([x = 0, y = 0], was) {
  const sideways = Math.abs(x) > Math.abs(y);
  const now = sideways ? (x < 0 ? 'left' : 'right') : y < 0 ? 'up' : 'down';
  const [big, small] = sideways ? [Math.abs(x), Math.abs(y)] : [Math.abs(y), Math.abs(x)];
  if (big < REST) return null;
  if (now === was) return now;
  if (was && small > big * 0.7) return was;
  return big > TILT ? now : null;
}

/**
 * read(): つながっている物の一覧 (navigator.getGamepads と同じ形)
 * onPress(名前, もう一度か), onLost(): 使っていた物が外れた
 */
export function createGamepad({ read, onPress, onLost }) {
  let pads = new Map(); // index → { stick, down }
  let used = null; // 最後に押された物の index
  let held = new Map(); // 名前 → 次にくり返す時刻

  return {
    /** active: false の間は、押しても何も起こさない (ほかの窓を見ているとき) */
    poll(now, active = true) {
      const next = new Map();
      const fresh = [];
      const names = new Set();
      for (const p of read()) {
        if (!p?.connected) continue;
        const old = pads.get(p.index);
        const stick = stickOf(p.axes, old?.stick);
        const down = new Set(); // どのボタンか。同じ名前のボタンでも、押すたびに 1 回と数える
        if (stick) down.add(stick);
        p.buttons.forEach((b, i) => { if ((b.pressed || b.value > 0.5) && nameOf(i, p.id)) down.add(i); });
        for (const key of down) {
          const name = typeof key === 'number' ? nameOf(key, p.id) : key;
          names.add(name);
          if (old?.down.has(key)) continue;
          used = p.index;
          fresh.push(name);
        }
        next.set(p.index, { stick, down });
      }
      const lost = used !== null && !next.has(used);
      pads = next;
      for (const name of held.keys()) if (!active || !names.has(name)) held.delete(name);
      if (active) {
        for (const name of fresh) {
          held.set(name, now + REPEAT.wait);
          onPress(name, false);
        }
        for (const name of DIRS) {
          if (!(now >= held.get(name))) continue;
          held.set(name, now + REPEAT.every);
          onPress(name, true);
        }
      }
      if (lost) {
        used = null;
        onLost();
      }
    },
    /** ジャンプを押しつづけているか */
    get hold() {
      return held.has('up') || FACES.some((name) => held.has(name));
    },
    /** ふるわせる。pattern は navigator.vibrate と同じ */
    rumble(pattern) {
      const duration = [pattern].flat().reduce((a, b) => a + b, 0);
      const pad = [...read()].find((p) => p?.index === used);
      pad?.vibrationActuator?.playEffect?.('dual-rumble', { duration, strongMagnitude: 0.5, weakMagnitude: 0.7 })?.catch?.(() => {});
    },
  };
}
