// 指・マウス・キーボードを、ゲームの操作 ('left' | 'right' | 'jump' | 'down') に直す。
//
// 指の決まり:
// - 指が少し動いた瞬間に反応する (離すのを待たない)
// - 1 回のスワイプで動くのは 1 レーンだけ。指を離さず続けたいときは、いったん止めるか向きを変える
// - 動かさずに触れていると TAP_TIME でジャンプ。そのまま押していれば「長押し」(ふわふわ滑空)

const TAP_TIME = 130;
const SLOP = 9; // これ以内の動きは「動いていない」とみなす (px)

const KEYS = {
  ArrowLeft: 'left', a: 'left', ArrowRight: 'right', d: 'right', ArrowUp: 'jump', w: 'jump', ' ': 'jump', ArrowDown: 'down', s: 'down',
};
const keyOf = (e) => (e.key.length === 1 ? e.key.toLowerCase() : e.key);

/**
 * mode() は いまの場面:
 *   'play' 走っている / 'toy' タイトルの遊び場 / 'spin' きせかえ (回す) / null 操作しない
 */
export function createInput({ canvas, buttons, mode, onAction, onTap, onSpin, onPoint }) {
  const touches = new Map();
  const heldKeys = new Set();
  const held = (action) => {
    for (const key of heldKeys) if (KEYS[key] === action) return true;
    return false;
  };
  const buttonPresses = new Map(); // 操作ごとに、まだ押している指を覚える

  const swipeLength = () => Math.min(46, Math.max(22, Math.min(window.innerWidth, window.innerHeight) * 0.06));

  function fire(t, action) {
    t.used = true;
    t.jumping = action === 'jump';
    t.from = { x: t.x, y: t.y };
    onAction(action);
  }

  function tap(t) {
    t.used = true;
    t.jumping = true;
    if (mode() === 'play') onAction('jump');
    else if (mode() === 'toy') onTap(t.x, t.y);
  }

  canvas.addEventListener('pointerdown', (e) => {
    if (!mode() || (e.pointerType === 'mouse' && e.button !== 0)) return;
    e.preventDefault();
    try {
      canvas.setPointerCapture(e.pointerId);
    } catch {
      /* 未対応ブラウザ */
    }
    const t = { x: e.clientX, y: e.clientY, from: { x: e.clientX, y: e.clientY }, start: { x: e.clientX, y: e.clientY }, dir: null, used: false, jumping: false, last: e.timeStamp };
    touches.set(e.pointerId, t);
    if (mode() !== 'spin') {
      t.timer = setTimeout(() => {
        if (!mode()) return clear();
        if (!t.used && Math.hypot(t.x - t.start.x, t.y - t.start.y) < SLOP) tap(t);
      }, TAP_TIME);
    }
  });

  canvas.addEventListener('pointermove', (e) => {
    if (e.pointerType === 'mouse') onPoint(e.clientX, e.clientY);
    const t = touches.get(e.pointerId);
    if (!t) return;
    if (!mode()) return clear(); // 触れたまま確認画面を開いた
    // まとめて届いた細かい動きも 1 つずつ見る (速いスワイプを取りこぼさない)
    const list = e.getCoalescedEvents?.() ?? [];
    for (const m of list.length ? list : [e]) track(t, m);
  });

  function track(t, m) {
    const dx = m.clientX - t.x;
    const quiet = m.timeStamp - t.last;
    t.last = m.timeStamp;
    t.x = m.clientX;
    t.y = m.clientY;
    if (mode() === 'spin') {
      if (Math.hypot(t.x - t.start.x, t.y - t.start.y) > SLOP) t.used = true;
      onSpin(dx);
      return;
    }
    const sx = t.x - t.from.x;
    const sy = t.y - t.from.y;
    if (quiet > 90) t.dir = null; // いったん止まったら、同じ向きにも続けて動ける
    if (t.dir) {
      // 同じ方向に進む間は起点を更新し、折り返しと直角の曲がりはそこから測る。
      // 斜めのまま進んだ分や、同じ座標が続けて届いた分は数えない。
      const forward = sx * t.dir.x + sy * t.dir.y;
      const across = Math.abs(t.dir.x ? sy : sx);
      if (forward >= across * 0.7) {
        t.from = { x: t.x, y: t.y };
        return;
      }
    }
    if (Math.max(Math.abs(sx), Math.abs(sy)) < swipeLength()) return;
    const sideways = Math.abs(sx) > Math.abs(sy);
    t.dir = sideways ? { x: Math.sign(sx), y: 0 } : { x: 0, y: Math.sign(sy) };
    fire(t, sideways ? (sx < 0 ? 'left' : 'right') : sy < 0 ? 'jump' : 'down');
  }

  function end(e) {
    const t = touches.get(e.pointerId);
    if (!t) return;
    clearTimeout(t.timer);
    touches.delete(e.pointerId);
    if (e.type === 'pointerup' && mode()) {
      track(t, e); // 速いスワイプでは、途中の pointermove が届かないこともある
      if (!t.used) tap(t);
    }
  }
  canvas.addEventListener('pointerup', end);
  canvas.addEventListener('pointercancel', end);
  canvas.addEventListener('lostpointercapture', end);
  canvas.addEventListener('contextmenu', (e) => e.preventDefault());

  // 画面のボタン: 触れた瞬間に反応する (click だと離すまで遅れる)
  for (const el of buttons) {
    const action = el.dataset.act;
    const ids = new Set();
    buttonPresses.set(action, ids);
    const release = (e) => {
      if (ids.delete(e.pointerId) && !ids.size) el.classList.remove('pressed');
    };
    el.addEventListener('pointerdown', (e) => {
      if (mode() !== 'play' || (e.pointerType === 'mouse' && e.button !== 0)) return;
      e.preventDefault();
      ids.add(e.pointerId);
      el.classList.add('pressed');
      onAction(action);
    });
    for (const type of ['pointerup', 'pointercancel', 'pointerleave', 'lostpointercapture']) el.addEventListener(type, release);
    el.addEventListener('contextmenu', (e) => e.preventDefault());
  }

  window.addEventListener('keydown', (e) => {
    const action = KEYS[keyOf(e)];
    if (!action || e.ctrlKey || e.metaKey || e.altKey) return;
    if (mode() !== 'play' && mode() !== 'toy') return;
    // キーボードでボタンを選んでいるときの スペース は、ボタンを押す操作
    if (e.key === ' ' && document.activeElement?.matches('button, a, input')) return;
    e.preventDefault();
    if (e.repeat) return;
    heldKeys.add(keyOf(e));
    onAction(action);
  });
  window.addEventListener('keyup', (e) => {
    heldKeys.delete(keyOf(e));
  });

  function clear() {
    for (const t of touches.values()) clearTimeout(t.timer);
    touches.clear();
    heldKeys.clear();
    for (const ids of buttonPresses.values()) ids.clear();
    for (const el of buttons) el.classList.remove('pressed'); // かくれたボタンには、指を離した知らせが来ない
  }
  window.addEventListener('blur', clear);

  return {
    /** ジャンプを押しつづけているか (キー・指・ボタンのどれでも) */
    get hold() {
      return Boolean(buttonPresses.get('jump')?.size) || held('jump') || [...touches.values()].some((t) => t.jumping);
    },
    /** 押しつづけている左右のキー */
    get dir() {
      return (held('right') ? 1 : 0) - (held('left') ? 1 : 0);
    },
    clear,
  };
}
