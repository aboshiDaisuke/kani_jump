// お話の場面を流す係。1 行ずつカットを替え、時間がたつか、さわられたら次の行へ進む。
// ことばと順番は story.js、見せ方は scenes.js、走る物の仕組みは movie.js。

import { WIPE_IN } from './lobby.js';
import { createTake } from './movie.js';
import { shotsOf } from './scenes.js';
import { SCENES } from './story.js';

const GUARD = { scene: 0.7, line: 0.25 }; // 出てすぐの操作は数えない。走っていたときの連打で、行が飛ばないように

/**
 * 流す物は、場面の番号 (story.js の SCENES) か、場面そのもの (openings.js)。場面そのものには番号がないので、index は null になる
 * prepare(world): その世界を読みはじめて、「用意ができたか」を返す関数を返す。worldFor(world): 読めなかったときに、かわりに出す世界
 * onLine(行, { index: 場面の番号, line: 何行目か }): 行が出た
 * onSeen(index): 場面を最後まで見た、または飛ばした
 */
export function createTheater({ view, react, wipe, onLine, onSeen, prepare = () => () => true, worldFor = (world) => world }) {
  const sceneOf = (item) => { const s = SCENES[item] ?? item; return { ...s, world: worldFor(s.world) }; };
  const indexOf = (item) => (item in SCENES ? item : null);
  const worldOf = (item) => (SCENES[item] ?? item).world;
  let list = []; // これから流す場面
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
    const [item] = list;
    const scene = sceneOf(item);
    onLine(scene.beats[line], { index: indexOf(item), line, id: scene.id }); // 札の大きさで写す所が決まるので、先に出す
    view.cut(take);
  }

  function open() {
    const [item] = list;
    shots = shotsOf(sceneOf(item), indexOf(item), SCENES.length - 1, look);
    line = 0;
    closing = false;
    view.enter('movie', { cut: true });
    roll();
  }

  /** いまの場面を閉じて、次の場面へ。なければ、布でかくれた所で終わる */
  function close() {
    closing = true;
    onSeen(indexOf(list.shift()));
    const world = list.length ? worldOf(list[0]) : take.shot.world;
    wipe.start(world, () => {
      if (list.length) {
        open();
        return;
      }
      take = null;
      done();
    }, { until: prepare(world) });
  }

  return {
    get take() { return take; },
    /** scenes: 場面の一覧。onOpen・onDone は、布で画面がかくれている間に呼ぶ (始まるとき・ぜんぶ終わったとき) */
    play(scenes, { color, calm, onOpen, onDone }) {
      list = [...scenes];
      look = { color, calm };
      done = onDone;
      wipe.start(worldOf(list[0]), () => {
        onOpen();
        open();
      }, { until: prepare(worldOf(list[0])) });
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
      rest.map(indexOf).forEach(onSeen);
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
