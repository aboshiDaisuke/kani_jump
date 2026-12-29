// 追加の世界 (guest) の景色を、画面とは別の処理係で組み立てる。走っている途中でも、画面が止まらない。
import { loadModelsOf } from './assets.js';
import { Builder } from './chunks.js';
import { LAYOUTS } from './layout/index.js';
import { packPlan } from './pack.js';

self.onmessage = async ({ data: { id, seed } }) => {
  try {
    await loadModelsOf(id);
    const { variants, build } = LAYOUTS[id];
    const plans = Array.from({ length: variants + 1 }, (_, i) => {
      const b = new Builder(id, seed + i + 1);
      b.skirt = i === variants;
      build(b, i, i === variants);
      return b.build();
    });
    const { packed, buffers } = packPlan(plans);
    self.postMessage({ packed }, buffers);
  } catch (err) {
    self.postMessage({ error: String(err?.stack ?? err) });
  }
};
