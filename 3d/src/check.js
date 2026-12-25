// なめらかさの確認表示。アドレスの後ろに ?check を付けたときだけ出る。
// カクつくパソコンで開いて、画面を写真にとれば、原因の見当がつく。外へは何も送らない。

export function showCheck(view, canvas) {
  const gl = canvas.getContext('webgl2');
  const card = gl.getExtension('WEBGL_debug_renderer_info');
  const name = String(gl.getParameter(card ? card.UNMASKED_RENDERER_WEBGL : gl.RENDERER));
  const box = document.createElement('pre');
  box.style.cssText = 'position:fixed;left:8px;bottom:8px;z-index:99;margin:0;padding:10px 14px;max-width:calc(100vw - 16px);box-sizing:border-box;background:#111;color:#fff;font:16px/1.5 monospace;white-space:pre-wrap;pointer-events:none;border-radius:6px';
  document.body.append(box);

  let gaps = [];
  let last = 0;
  let from = 0;
  let worst = 0; // 始まってから いちばん長く止まった時間
  requestAnimationFrame(function tick(now) {
    requestAnimationFrame(tick);
    if (last && !document.hidden) gaps.push(now - last);
    last = now;
    from ||= now;
    if (now - from < 1000) return;
    from = now;
    if (!gaps.length) return;
    const total = gaps.reduce((a, b) => a + b, 0);
    const long = Math.max(...gaps);
    worst = Math.max(worst, long);
    const { period, every, quality, ratio, gpu, power } = view.info;
    const skips = gaps.filter((g) => g > period * 1.5).length;
    box.textContent = [
      `毎秒 ${Math.round((gaps.length * 1000) / total)} コマ（モニター ${Math.round(1000 / period)}Hz）`,
      `とんだコマ ${skips} / ${gaps.length}　長いコマ ${Math.round(long)}ms（最長 ${Math.round(worst)}ms）`,
      `絵にかかる時間 ${gpu ? `${gpu.toFixed(1)}ms` : '測れない'}　${every > 1 ? `${every} 回に 1 回 描く` : '毎回 描く'}　見立て ${power ? `${power.perM.toFixed(1)} + ${power.fixed.toFixed(1)}` : 'なし'}`,
      `画質 段${view.level} ${quality}　絵 ${canvas.width}×${canvas.height}（細かさ ${ratio.toFixed(2)}）`,
      `画面 ${innerWidth}×${innerHeight} ×${devicePixelRatio}`,
      name,
    ].join('\n');
    gaps = [];
  });
}
