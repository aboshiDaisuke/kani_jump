// 貝がらの列を、左・中・右へ散らす。障害物は動かさない (1 つのレーンにだけ何かある部品は、部品ごと横へ移すことがある)。
//
// 部品表 (patterns.js) の列は、ほとんどが まん中に書いてある。「LlL」のように どのレーンも同じ障害物なら、
// 列は どのレーンを通ってもよい。そういう所だけ、その面で まだ少ないレーンへ移す。
// 列を全部つなげると安全な通り道になる、という部品表の約束は そのまま守る:
//   - もとの通り道と同じ障害物のあるレーンへしか移さない
//   - 列の途中で となりへ移るのは、間に障害物がなく、手の動く時間 (STEP_TIME) がある所だけ

const STEP_TIME = 0.3; // となりのレーンへ 1 つ移るのに見ておく秒数
const MOVE_COST = 0.6; // 列の途中で曲がるのは、かたよりが大きいときだけにする
const HOP_COST = 0.3; // 前の列の終わりから、遠いレーンへは なるべく飛ばさない
const MARKS = 'ojPHYlbmcf';
const COUNT = { o: 2, j: 5, l: 5, m: 5, b: 3, f: 3, c: 5, P: 1, H: 1, Y: 3 };
const blockOf = (c) => (MARKS.includes(c) && 'ojPHY'.includes(c) ? '.' : c.toUpperCase());

/** 印の貝がらが並ぶ時間 (その段の時刻からの秒数) */
function spanOf(c, beat) {
  if (c === 'o') return [0, beat / 2];
  if (c === 'b' || c === 'f') return [-0.13, 0.13];
  if (c === 'c') return [-0.28, 0.71];
  if (c === 'Y') return [-beat, 0.4];
  if (c === 'P') return [0, 0];
  return [-0.28, 0.28];
}

const hopCost = (tally, lane) => HOP_COST * Math.abs(lane - (tally.end ?? 1));

/** ちびキャラ 1 体だけ、のように列も物も同じ 1 つのレーンにある部品を、いちばん少ないレーンへ丸ごと移す。そうでなければ null */
function moveWhole(rows, tally) {
  const used = [0, 1, 2].filter((lane) => rows.some((row) => row[lane] !== '.'));
  if (used.length !== 1 || rows.every((row) => 'ojPHY.'.includes(row[used[0]]))) return null;
  const shells = rows.reduce((n, row) => n + (COUNT[row[used[0]]] ?? 0), 0);
  const total = tally[0] + tally[1] + tally[2] + 1;
  const cost = (lane) => (shells * 3 * tally[lane]) / total + hopCost(tally, lane);
  const lane = [1, 0, 2].reduce((a, b) => (cost(b) < cost(a) ? b : a));
  tally[lane] += shells;
  tally.end = lane;
  return rows.map((row) => [0, 1, 2].map((i) => (i === lane ? row[used[0]] : '.')).join(''));
}

/** rows の列を、tally (これまでに左・中・右へ置いた数。end は最後の列の終わったレーン) の少ないほうへ移した rows を返す。tally も数え足す。whole: 部品ごと移してもよい */
export function spreadRows(rows, beat, tally, whole = false) {
  const moved = whole && moveWhole(rows, tally);
  if (moved) return moved;
  const nodes = [];
  rows.forEach((row, r) => [...row].forEach((c, lane) => { if (MARKS.includes(c)) nodes.push({ r, c, lane }); }));
  const single = nodes.every((n, i) => !i || n.r > nodes[i - 1].r);
  if (!nodes.length || !single) return rows;

  const block = rows.map((row) => [...row].map(blockOf));
  const same = (r, lane, from) => block[r][lane] === block[r][from];
  /** from 段から to 段まで、もとの lane0 のかわりに lane を走っても同じか */
  const alike = (from, to, lane, lane0) => {
    for (let r = Math.max(0, from); r <= Math.min(rows.length - 1, to); r++) if (!same(r, lane, lane0)) return false;
    return true;
  };
  const clear = (from, to, a, b) => {
    for (let r = from; r <= to; r++) for (let lane = Math.min(a, b); lane <= Math.max(a, b); lane++) if (block[r][lane] !== '.') return false;
    return true;
  };
  const canGo = (p, n, a, b) => {
    if (a === p.lane && b === n.lane) return true;
    if (a === b && p.lane === n.lane) return alike(p.r, n.r, a, p.lane);
    const gap = n.r * beat + spanOf(n.c, beat)[0] - p.r * beat - spanOf(p.c, beat)[1];
    if (a !== b && gap < STEP_TIME * Math.abs(a - b) - 1e-9) return false;
    return same(p.r, a, p.lane) && same(n.r, b, n.lane) && clear(p.r + 1, n.r - 1, a, b);
  };

  const total = tally[0] + tally[1] + tally[2] + 1;
  const costOf = (n, lane) => (COUNT[n.c] * 3 * tally[lane]) / total + (lane === n.lane ? 0 : 0.01);
  const first = nodes[0];
  const last = nodes.at(-1);
  let best = [0, 1, 2].map((lane) => ({ path: [lane], cost: alike(first.c === 'Y' ? first.r - 1 : 0, first.r, lane, first.lane) ? costOf(first, lane) + hopCost(tally, lane) : Infinity }));
  for (let i = 1; i < nodes.length; i++) {
    const [p, n] = [nodes[i - 1], nodes[i]];
    best = [0, 1, 2].map((lane) => {
      let top = { path: [], cost: Infinity };
      if (n.c === 'Y' && !alike(n.r - 1, n.r, lane, n.lane)) return top; // はねる袋の、すぐ先
      best.forEach((b, from) => {
        const cost = b.cost + costOf(n, lane) + MOVE_COST * Math.abs(from - lane);
        if (cost < top.cost && canGo(p, n, from, lane)) top = { path: [...b.path, lane], cost };
      });
      return top;
    });
  }
  best.forEach((b, lane) => { if (!alike(last.r, rows.length - 1, lane, last.lane)) b.cost = Infinity; });
  const { path } = best.reduce((a, b) => (b.cost < a.cost ? b : a));

  const out = rows.map((row) => [...row]);
  for (const n of nodes) out[n.r][n.lane] = block[n.r][n.lane];
  nodes.forEach((n, i) => {
    out[n.r][path[i]] = n.c;
    tally[path[i]] += COUNT[n.c];
  });
  tally.end = path.at(-1);
  return out.map((row) => row.join(''));
}
