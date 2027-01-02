const CHECK_INTERVAL = 30_000;

/**
 * 新しい版が届いたら、遊んでいないとき (タイトル画面) に切り替えて、開き直す。
 * 何もしないと、ゲームのタブが 1 つでも開いているあいだ、ずっと前の版のまま動く。
 * 返り値は、タイトルやタブにもどるたびに呼ぶ関数。
 */
export function keepFresh({ workers, isIdle, reload }) {
  if (!workers) return () => {};
  let first = !workers.controller; // 初回の登録だけは、いま開いた版と同じ
  let registration = null;
  let checking = false;
  let nextCheck = 0;
  let changed = false;
  let reloading = false;
  const settle = () => {
    if (first || reloading || !isIdle()) return;
    if (changed) {
      reloading = true;
      reload();
    } else registration?.waiting?.postMessage({ type: 'SKIP_WAITING' });
  };
  workers.addEventListener('controllerchange', () => {
    if (first) {
      first = false;
      return;
    }
    changed = true;
    settle();
  });
  // タブを開いたまま公開された版も探す。起動時の登録だけでは、復帰しても気づけない。
  async function check() {
    if (checking || Date.now() < nextCheck) return;
    checking = true;
    try {
      if (registration) {
        nextCheck = Date.now() + CHECK_INTERVAL;
        await registration.update?.();
      } else {
        registration = await workers.register('./sw.js');
        const follow = () => registration.installing?.addEventListener('statechange', settle);
        registration.addEventListener('updatefound', follow);
        follow();
      }
      settle();
    } catch {
      // 通信できなくても今の版で遊べる。次の復帰で登録・確認をやり直す。
      nextCheck = Date.now() + CHECK_INTERVAL;
    } finally {
      checking = false;
    }
  }
  check();
  return () => {
    if (!isIdle() || reloading) return;
    if (changed || registration?.waiting) return settle();
    if (registration?.installing || (registration && first)) return;
    return check();
  };
}
