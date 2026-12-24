// お話の場面を流す係。1 行ずつカットを替え、時間がたつか、さわられたら次の行へ進む。
// ことばと順番は story.js、見せ方は scenes.js、走る物の仕組みは movie.js。

import { WIPE_IN } from './lobby.js';
import { createTake } from './movie.js';
import { shotsOf } from './scenes.js';
import { SCENES } from './story.js';

const GUARD = { scene: 0.7, line: 0.25 }; // 出てすぐの操作は数えない。走っていたときの連打で、行が飛ばないように

/**
 * onLine(行, { index: 場面の番号, line: 何行目か }): 行が出た
 * onSeen(index): 場面を最後まで見た、または飛ばした
 */
export function createTheater({ view, react, wipe, onLine, onSeen }) {
  let list = []; // これから流す場面の番号
  let shots = [];
  let line = 0;
  let take = null;
  let mood = '';
  let look = null; // { color, calm }
  let done = null; // 終わったときに呼ぶ
  let age = 0;
  let closing = false;

  function roll() {
    take = createTake(shots[line], look.color);
    mood = '';
    age = 0;
    const [index] = list;
    onLine(SCENES[index].beats[line], { index, line }); // 札の大きさで写す所が決まるので、先に出す
    view.cut(take);
  }

  function open() {
    const [index] = list;
    shots = shotsOf(SCENES[index], index, SCENES.length - 1, look);
    line = 0;
    closing = false;
    view.enter('movie', { cut: true });
    roll();
  }

  /** いまの場面を閉じて、次の場面へ。なければ、布でかくれた所で終わる */
  function close() {
    closing = true;
    onSeen(list.shift());
    wipe.start(list.length ? SCENES[list[0]].world : take.shot.world, () => {
      if (list.length) {
        open();
        return;
      }
      take = null;
      done();
    });
  }

  return {
    get take() { return take; },
    /** scenes: 場面の番号の一覧。onOpen・onDone は、布で画面がかくれている間に呼ぶ (始まるとき・ぜんぶ終わったとき) */
    play(scenes, { color, calm, onOpen, onDone }) {
      list = [...scenes];
      look = { color, calm };
      done = onDone;
      wipe.start(SCENES[list[0]].world, () => {
        onOpen();
        open();
      });
    },
    /** 次の行へ */
    next() {
      if (!take || closing || age < (line === 0 ? GUARD.scene : GUARD.line)) return;
      this.advance();
    },
    advance() {
      if (line + 1 < shots.length) {
        line += 1;
        roll();
      } else {
        close();
      }
    },
    /** 残りの場面も、ぜんぶ飛ばす */
    skip() {
      if (!take) return;
      const rest = list.splice(closing ? 0 : 1);
      if (!closing) close();
      rest.forEach(onSeen);
    },
    step(dt) {
      if (!take) return;
      age += dt;
      for (const e of take.step(dt)) react(e, take.run.state);
      if (take.mood !== mood) view.miku.setMood((mood = take.mood));
      if (closing) return;
      const left = take.seconds - take.time;
      if (left <= (line + 1 < shots.length ? 0 : WIPE_IN)) this.advance();
    },
  };
}
