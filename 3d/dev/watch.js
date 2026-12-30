// 開発サーバーだけ: ?watch で、ボス戦を 10 体つづけて自動で遊んで見せる。?watch=kyoto なら、そのボスから。
// 遊んだ記録は残るので、ふだん遊ぶ localhost ではなく 127.0.0.1 で開く。
import { createBot } from '../test/bot.js';
import { stageById } from '../src/stages.js';

const BOSSES = {
  gotanda: '五反田', beach: '海', town: '町', kyoto: '京都', festival: 'おまつり',
  snow: '雪', paris: 'パリ', newyork: 'ニューヨーク', cyber: 'サイバー', home: '最後の海',
};
const IDS = Object.keys(BOSSES);
const FPS = 60;

export function watch(kani, from) {
  let at = Math.max(0, IDS.indexOf(from));
  let bot = null;
  let rest = 0; // 勝った場面を見せている秒数
  let owed = 0;
  let last = 0;

  const bar = document.createElement('div');
  bar.style.cssText = 'position:fixed;left:0;right:0;bottom:8px;z-index:99;display:flex;flex-wrap:wrap;gap:6px;justify-content:center';
  const buttons = IDS.map((id, i) => {
    const b = document.createElement('button');
    b.textContent = BOSSES[id];
    b.addEventListener('click', () => play(i));
    bar.append(b);
    return b;
  });
  document.body.append(bar);

  function play(i) {
    at = i % IDS.length;
    rest = owed = 0;
    buttons.forEach((b, n) => {
      b.style.cssText = `font:700 14px sans-serif;padding:6px 12px;border:0;border-radius:99px;cursor:pointer;color:#fff;background:${n === at ? '#e0453a' : 'rgba(0,0,0,.6)'}`;
      b.blur();
    });
    bot = createBot({ color: kani.state.save.color, greedy: true });
    const stage = stageById(`boss-${IDS[at]}`);
    kani.start({ stage, seed: stage.seed });
  }

  function frame(now) {
    requestAnimationFrame(frame);
    const dt = Math.min(0.1, (now - last) / 1000);
    last = now;
    const { run } = kani.state;
    if (!bot || !run) return;
    if (run.phase === 'run') {
      // ボットは 1 秒に 60 回考える
      for (owed += dt * FPS; owed >= 1; owed--) for (const a of bot.actions(run)) kani.act(a);
      return;
    }
    if (run.phase === 'ready') return;
    rest += dt;
    if (rest > 4) play(run.phase === 'cleared' ? at + 1 : at); // 負けたら、もう一度
  }
  requestAnimationFrame(frame);
  // 音は、画面をさわるまで出せない
  addEventListener('pointerup', () => { if (!bot) setTimeout(() => { if (!bot) play(at); }); }, { capture: true });
}
