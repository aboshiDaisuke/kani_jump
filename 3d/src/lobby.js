// タイトルの進行役。ムービーを流し、さわられたら遊び場へ替わり、しばらく何もなければムービーへ戻る。
// ムービーの台本は movie.js、遊び場のルールは playground.js。

import { createMovie, beatOf, BEAT } from './movie.js';

const IDLE = 12; // 何秒さわられなければ、ムービーへ戻るか
export const WIPE_IN = 0.13;
const WIPE_OUT = 0.18;

/** 布がさっと横切る場面の切りかえ。真ん中で画面が全部かくれた瞬間に onCover を呼ぶ */
export function createWipe(draw) {
  let t = null; // -WIPE_IN → 0 (全部かくれる) → WIPE_OUT
  let covered = null;
  let side = 1;
  let ready = () => true;
  return {
    get busy() { return t !== null; },
    /** 布でかくれたまま、用意を待っているか */
    get waiting() { return t === 0 && Boolean(covered) && !ready(); },
    /** 布の進む向き (1 = 右へ) */
    get side() { return side; },
    /** covered: true なら、かくれた所から始める。until(): 用意ができたか。できるまで、かくれたまま待つ */
    start(world, onCover, { covered: from = false, until = () => true } = {}) {
      covered?.(); // 前の切りかえが途中なら、先に済ませる
      covered = onCover;
      ready = until;
      side = -side;
      t = from ? 0 : -WIPE_IN;
      draw(from ? 0 : -1, side, world);
    },
    step(dt) {
      if (t === null) return;
      if (covered && t >= 0 && !ready()) return;
      if (covered && t >= 0) {
        const act = covered;
        covered = null;
        act();
        t = Math.min(dt, 0.02); // 用意に時間がかかっても、次の絵が出るまで開かない
      } else {
        t += dt;
        if (covered && t >= 0) t = 0;
      }
      if (t >= WIPE_OUT) {
        t = null;
        draw(null);
      } else {
        draw(t < 0 ? -((-t / WIPE_IN) ** 1.5) : (t / WIPE_OUT) ** 1.5, side);
      }
    },
  };
}

/**
 * musicBeat(): タイトルの曲がいま何拍目か (鳴っていなければ null)
 * onPlay(at): 遊び場へ替わる。at = みくちゃんのいる所
 */
export function createLobby({ view, react, wipe, musicBeat, onPlay, onMovie }) {
  let mode = 'off'; // 'off' | 'opening' (布でかくしている間) | 'movie' | 'play'
  let movie = null;
  let next = 0; // つぎに流すカット
  let idle = 0;
  let color = 'pink';
  let calm = false;
  let mood = '';

  const rollShot = () => {
    next = movie.index + 1;
    mood = '';
    movie.take.side = wipe.side; // 布の動く向きに、カメラも振る (布は毎回、逆の向きから来る)
    view.cut(movie.take);
  };

  function playMovie() {
    mode = 'movie';
    movie = createMovie({ color, index: next });
    view.enter('movie', { cut: true });
    rollShot();
    onMovie();
  }

  function play(cut = false) {
    mode = 'play';
    idle = 0;
    const p = movie?.take.run.state.player;
    onPlay(p && !cut ? { x: p.x, y: p.y } : { x: 0, y: 0 });
    view.miku.setMood('normal');
    view.enter('title', { cut });
  }

  /** 曲の小節の頭からのずれ (拍)。-2〜2 */
  function offBeat() {
    const beat = musicBeat();
    if (beat === null) return 0;
    const now = beatOf(movie.index) + movie.take.beat;
    return ((((now - beat + 2) % 4) + 4) % 4) - 2;
  }

  return {
    get mode() { return mode; },
    get take() { return mode === 'movie' ? movie.take : null; },
    get index() { return movie?.index ?? 0; },
    /** ムービーの頭から数えて、いま何拍目か (曲が鳴っていないときの、拍のもと) */
    get beat() { return mode === 'movie' ? beatOf(movie.index) + movie.take.beat : 0; },

    /** タイトルを開く。動きをへらす設定のときは、ムービーを流さず遊び場だけ */
    open({ color: tint, calm: still, from = null, covered = false }) {
      color = tint;
      calm = still;
      if (calm) {
        play(true);
        return;
      }
      mode = 'opening';
      const index = from ?? next; // 前の切りかえが途中でも、決めたカットから始める
      wipe.start(createMovie({ color, index }).take.shot.world, () => {
        if (mode !== 'opening') return; // かくれる前に、もう走りだした
        next = index;
        playMovie();
      }, { covered });
    },
    close() {
      mode = 'off';
    },
    setColor(id) {
      color = id;
      movie?.setColor(id);
    },
    /** さわられた。ムービーの途中なら、カメラが遊び場へ移る */
    touch() {
      idle = 0;
      if (mode !== 'movie') return;
      play();
    },

    step(dt) {
      if (mode === 'movie') {
        const { take } = movie;
        // 曲が鳴っていたら、気づかれないくらい少しずつ速さを変えて、小節の頭をそろえる
        const pace = 1 - Math.min(0.08, Math.max(-0.08, offBeat() * 0.25));
        for (const e of take.step(dt * pace)) react(e, take.run.state);
        if (take.mood !== mood) view.miku.setMood((mood = take.mood));
        if (!wipe.busy && take.seconds - take.time <= WIPE_IN) {
          wipe.start(movie.next.world, () => {
            if (mode !== 'movie') return;
            movie.cut();
            rollShot();
          });
        }
      } else if (mode === 'play' && !calm) {
        idle += dt;
        if (idle < IDLE || wipe.busy) return;
        // 曲が鳴っていたら、小節の頭でムービーに戻る
        const beat = musicBeat();
        if (beat !== null && (4 - (beat % 4)) * BEAT > WIPE_IN + dt) return;
        wipe.start(createMovie({ color, index: next }).take.shot.world, () => { if (mode === 'play') playMovie(); });
      }
    },
  };
}
