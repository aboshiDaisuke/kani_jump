/**
 * 新しい版が届いたら、遊んでいないとき (タイトル画面) に切り替えて、開き直す。
 * 何もしないと、ゲームのタブが 1 つでも開いているあいだ、ずっと前の版のまま動く。
 * 返り値は、タイトルにもどるたびに呼ぶ関数。
 */
export function keepFresh({ workers, isIdle, reload }) {
  if (!workers) return () => {};
  let first = !workers.controller; // 初回の登録だけは、いま開いた版と同じ
  let waiting = null;
  let changed = false;
  const settle = () => {
    if (first || !isIdle()) return;
    if (changed) { changed = false; reload(); } else waiting?.postMessage({ type: 'SKIP_WAITING' });
  };
  workers.addEventListener('controllerchange', () => {
    waiting = null;
    if (first) {
      first = false;
      return;
    }
    changed = true;
    settle();
  });
  workers.register('./sw.js').then((registration) => {
    const arrived = () => { waiting = registration.waiting; settle(); };
    const follow = () => registration.installing?.addEventListener('statechange', arrived);
    registration.addEventListener('updatefound', follow);
    follow();
    arrived();
  }).catch(() => {});
  return settle;
}
