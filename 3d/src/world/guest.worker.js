// 追加の世界 (guest) の景色と空の色を、画面とは別の処理係で用意する。走っている途中でも、画面が止まらない。
import { horizonColor, loadModelsOf, openSky, props, skyAmbient } from './assets.js';
import * as THREE from 'three';
import { Builder } from './chunks.js';
import { LAYOUTS } from './layout/index.js';
import { packMovingProps, packPlan } from './pack.js';

self.onmessage = async ({ data: { id, seed, bounce } }) => {
  try {
    const [sky] = await Promise.all([openSky(id), loadModelsOf(id)]);
    const soft = skyAmbient(id, new THREE.Color().fromArray(bounce));
    const colors = { horizon: horizonColor(id).toArray(), up: soft.up.toArray(), side: soft.side.toArray(), down: soft.down.toArray() };
    const { variants, build, rails } = LAYOUTS[id];
    const plans = Array.from({ length: variants + 1 }, (_, i) => {
      const b = new Builder(id, seed + i + 1);
      b.skirt = i === variants;
      build(b, i, i === variants);
      return b.build();
    });
    const { packed, buffers } = packPlan(plans);
    // 景色は組み立て済み。画面で動かす小物だけを添えて、同じ街を二度読まない
    const parts = packMovingProps(id, rails, props, buffers);
    self.postMessage({ packed, sky, colors, parts }, [...buffers, sky]);
  } catch (err) {
    self.postMessage({ error: String(err?.stack ?? err) });
  }
};
