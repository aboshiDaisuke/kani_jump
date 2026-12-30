// コマの間隔をそろえる。three.js にも画面にもさわらないので、架空のモニターでテストできる (test/pace.test.js)。
//
// なめらかに見えるかどうかは、コマの数よりも「間隔がそろっているか」で決まる。
//   ・時計の小さなゆれは、モニターの更新の間隔に合わせてならす (ゆれのまま動かすと、速さが細かく変わって見える)
//   ・間に合わないときは、60 と 30 のあいだを行き来させず、2 回に 1 回・3 回に 1 回と、そろえて描く (every)

const FRAME = 1000 / 60;
const WINDOW = 90; // 何コマぶんの間隔を見て、モニターの速さを決め直すか
const LONG = 250; // これより長くあいたら、別のタブを見ていたなど。つづきから始める (ms)

/** スマホで、何回に 1 回描くか。120Hz の画面でも約 60 コマにおさえ、熱で だんだん遅くなるのを防ぐ */
export const calmEvery = (period) => Math.max(1, Math.floor(FRAME / period + 0.1));

export function createPacer({ period = FRAME, every = 1 } = {}) {
  let tick = null; // 前に呼ばれた時刻
  let shown = null; // 前に描いた時刻
  let debt = 0; // 本当の時間と、ならした時間の差
  let loose = 0; // 更新の間隔に乗っていないコマの割合 (可変の更新のモニターなど)
  let gaps = [];

  function learn(gap) {
    gaps.push(gap);
    if (gaps.length < WINDOW) return;
    const sorted = gaps.sort((a, b) => a - b);
    gaps = [];
    const mid = sorted[WINDOW >> 1];
    const steady = sorted[Math.floor(WINDOW * 0.8)] - sorted[Math.floor(WINDOW * 0.2)] < mid * 0.12;
    const times = mid / period;
    if (Math.abs(times - 1) < 0.1) period += (mid - period) * 0.5;
    // 窓を別のモニターへ動かした。ちょうど 2 倍・3 倍のときは、絵が間に合っていないだけかもしれないので変えない
    else if (steady && (times < 0.9 || Math.abs(times - Math.round(times)) > 0.12)) period = mid;
  }

  return {
    /** モニターの更新の間隔 (ms) */
    get period() { return period; },
    /** 何回の更新に 1 回描くか */
    get every() { return every; },
    set every(n) { every = Math.max(1, n); },
    /** 前に描いてから、本当は何 ms たったか */
    raw: 0,

    /** モニターの更新のたびに呼ぶ。描く番なら、進める秒数を返す。まだなら null */
    next(now) {
      if (tick !== null && now - tick < LONG) learn(now - tick);
      tick = now;
      if (shown === null) {
        shown = now;
        return null;
      }
      const raw = now - shown;
      if (every > 1 && raw < (every - 0.5) * period) return null; // 毎回描くときは飛ばさない (WebKit の時計は、半分より短くゆれることがある)
      shown = now;
      this.raw = raw;
      if (raw > LONG) {
        debt = 0;
        return FRAME / 1000;
      }
      const even = Math.max(1, Math.round(raw / period)) * period;
      loose += ((Math.abs(raw - even) > period * 0.3 ? 1 : 0) - loose) * 0.05;
      if (loose > 0.3) {
        debt = 0;
        return Math.min(0.1, raw / 1000);
      }
      debt += raw - even;
      const pay = debt * 0.1; // 差は少しずつ返す。曲や本当の時間とはずれない
      debt -= pay;
      return Math.min(0.1, (even + pay) / 1000);
    },
  };
}
