import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { registerHooks } from 'node:module';
import { Box3, Vector3 } from 'three';

// 描画に必要な画像の読み込みだけを外し、実際の配置と Builder の変換を使う。
const hooks = registerHooks({
  load(url, context, next) {
    if (url.endsWith('/world/assets.js')) return { format: 'module', source: 'export const props = new Map(), decalCells = {};', shortCircuit: true };
    if (url.endsWith('/world/materials.js')) return { format: 'module', source: 'export const materials = () => ({});', shortCircuit: true };
    return next(url, context);
  },
});
const { LAYOUTS } = await import('../src/world/layout/index.js');
const { Builder, LENGTH } = await import('../src/world/chunks.js');
const { props } = await import('../src/world/assets.js');
hooks.deregister();

test('京都は 18 区画で全 15 種類を巡り、同じ通りは最大 2 回、しょうゆ蔵は 1 回', () => {
  const { order, variants } = LAYOUTS.kyoto;
  assert.equal(order.length, 18);
  assert.equal(variants, 15);
  for (let i = 0; i < variants; i++) {
    const count = order.filter((n) => n === i).length;
    assert.ok(count >= 1 && count <= 2, `種類 ${i} が ${count} 回`);
  }
  assert.equal(order.filter((n) => n === 12).length, 1);
});

test('横切る乗り物は停車・加減速を含め、反対側の端まで進んでから繰り返す', () => {
  for (const layout of Object.values(LAYOUTS)) {
    for (const rail of Object.values(layout.rails ?? {}).flat()) {
      // 曲がる電車は走った距離で出発。雪山のゴンドラは 1 台ぶん進むと次の車両が同じ位置に来る。
      if (rail.path || rail.train.startsWith('s_gondola')) continue;
      const seconds = 2 * 92 / rail.speed + (rail.wait ? 3.2 + rail.wait : 0);
      assert.ok(rail.every >= seconds, `${rail.train} の周期 ${rail.every} 秒、必要 ${seconds} 秒`);
    }
  }
});

// GLB の全パーツの頂点範囲を合わせる。看板やひさしの張り出しも含む。
function loadBounds(world) {
  const file = readFileSync(new URL(`../src/models/${world}.glb`, import.meta.url));
  const glb = JSON.parse(file.subarray(20, 20 + file.readUInt32LE(12)));
  for (const node of glb.nodes) {
    const box = new Box3();
    for (const part of glb.meshes[node.mesh].primitives) {
      const position = glb.accessors[part.attributes.POSITION];
      for (const end of [position.min, position.max]) box.expandByPoint(new Vector3(...end).multiplyScalar(part.extras.step));
    }
    props.set(node.name, { name: node.name, box, lights: [], glows: [] });
  }
}

function buildings(world, variant, names) {
  const b = new Builder(world, 1);
  LAYOUTS[world].build(b, variant, false);
  return b.items.filter(({ prop }) => names.test(prop.name)).map(({ prop, m }) => {
    const box = prop.box.clone().applyMatrix4(m);
    return { name: prop.name, box, start: -box.max.z, end: -box.min.z };
  });
}

loadBounds('town');
loadBounds('newyork');

test('商店街とニューヨークの店が隣の建物や次の区画に食い込まない', () => {
  for (const [world, variant, names, count] of [
    ['town', 4, /^t_(bld1|dango)$/, 2],
    ['town', 11, /^t_(cafe|bld2|ie2)$/, 3],
    ['town', 14, /^t_bld/, 7],
    ['newyork', 3, /^ny_(deco.|hotel|florist|brick4)$/, 5],
    ['newyork', 8, /^ny_(grocer|fish|brick4|deli|florist)$/, 8],
    ['newyork', 13, /^ny_(deli|diner|fish|china.)$/, 8],
    ['newyork', 14, /^ny_(florist|brick.)$/, 9],
    ['newyork', 15, /^ny_(ware.|brick.|deco.)$/, 6],
  ]) {
    const list = buildings(world, variant, names);
    assert.equal(list.length, count, `${world} ${variant}`);
    for (const [i, a] of list.entries()) {
      assert.ok(a.start >= 0 && a.end <= LENGTH, `${variant} ${a.name} がはみ出す`);
      for (const b of list.slice(i + 1)) assert.ok(!a.box.intersectsBox(b.box), `${variant} ${a.name} と ${b.name}`);
    }
  }
});

test('踏切の先のマンションと高架駅のビルは線路から離れ、両側の階段がホームに届く', () => {
  const tower = buildings('town', 4, /^t_tower$/).find((a) => a.box.min.x > 0);
  const crossing = LAYOUTS.town.rails[4][0].path.at(-1)[1];
  assert.ok(tower.end < crossing - 1.9 || tower.start > crossing + 1.9);
  const [track] = buildings('newyork', 3, /^ny_el$/);
  for (const b of buildings('newyork', 3, /^ny_(deco.|hotel|florist|brick4|tall.)$/)) {
    assert.ok(!b.box.intersectsBox(track.box), b.name);
  }
  const stairs = buildings('newyork', 3, /^ny_stairs$/);
  assert.equal(stairs.length, 2);
  // ホームは線路の中心から手前 4.1 m (props_newyork.py)。
  const platform = LENGTH / 2 - 4.1;
  for (const s of stairs) assert.ok(s.start < platform && platform < s.end);
});
