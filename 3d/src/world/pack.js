// 組み立てた景色を、処理係から画面へ渡せる形に直す。同じ数の列を使い回している所は、渡したあとも使い回す。
import * as THREE from 'three';

const GEOMETRY = '#geometry';

export function packPlan(plan) {
  const buffers = new Set();
  const seen = new Map();
  const attribute = (a) => {
    if (!a) return null;
    if (!seen.has(a)) {
      buffers.add(a.array.buffer);
      seen.set(a, { array: a.array, size: a.itemSize, normalized: a.normalized });
    }
    return seen.get(a);
  };
  const walk = (v) => {
    if (v?.isBufferGeometry) {
      const s = v.boundingSphere;
      return {
        [GEOMETRY]: true, index: attribute(v.index), userData: v.userData, range: { ...v.drawRange },
        attributes: Object.fromEntries(Object.entries(v.attributes).map(([k, a]) => [k, attribute(a)])),
        sphere: s && [...s.center.toArray(), s.radius],
      };
    }
    if (Array.isArray(v)) return v.map(walk);
    if (v && typeof v === 'object') return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, walk(x)]));
    return v;
  };
  return { packed: walk(plan), buffers: [...buffers] };
}

export function unpackPlan(packed) {
  const seen = new Map();
  const attribute = (a) => {
    if (!seen.has(a)) seen.set(a, new THREE.BufferAttribute(a.array, a.size, a.normalized));
    return seen.get(a);
  };
  const walk = (v) => {
    if (v?.[GEOMETRY]) {
      const g = new THREE.BufferGeometry();
      if (v.index) g.setIndex(attribute(v.index));
      for (const [k, a] of Object.entries(v.attributes)) g.setAttribute(k, attribute(a));
      g.userData = v.userData;
      g.setDrawRange(v.range.start, v.range.count);
      if (v.sphere) g.boundingSphere = new THREE.Sphere(new THREE.Vector3(...v.sphere), v.sphere[3]);
      return g;
    }
    if (Array.isArray(v)) return v.map(walk);
    if (v && typeof v === 'object') return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, walk(x)]));
    return v;
  };
  return walk(packed);
}

/** 組み立てた景色の、すべての形 */
export function geometriesOf(v, out = new Set()) {
  if (v?.isBufferGeometry) out.add(v);
  else if (v && typeof v === 'object') Object.values(v).forEach((x) => geometriesOf(x, out));
  return out;
}
