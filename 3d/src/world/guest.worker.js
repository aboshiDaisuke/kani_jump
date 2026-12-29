// 追加の世界 (guest) の景色と空の色を、画面とは別の処理係で用意する。走っている途中でも、画面が止まらない。
import { horizonColor, loadModelsOf, openSky, skyAmbient } from './assets.js';
import * as THREE from 'three';
import { Builder } from './chunks.js';
import { LAYOUTS } from './layout/index.js';
import { packPlan } from './pack.js';

self.onmessage = async ({ data: { id, seed, bounce } }) => {
  try {
    const [sky] = await Promise.all([openSky(id), loadModelsOf(id)]);
    const soft = skyAmbient(id, new THREE.Color().fromArray(bounce));
    const colors = { horizon: horizonColor(id).toArray(), up: soft.up.toArray(), side: soft.side.toArray(), down: soft.down.toArray() };
    const { variants, build } = LAYOUTS[id];
    const plans = Array.from({ length: variants + 1 }, (_, i) => {
      const b = new Builder(id, seed + i + 1);
      b.skirt = i === variants;
      build(b, i, i === variants);
      return b.build();
    });
    const { packed, buffers } = packPlan(plans);
    self.postMessage({ packed, sky, colors }, [...buffers, sky]);
  } catch (err) {
    self.postMessage({ error: String(err?.stack ?? err) });
  }
};
