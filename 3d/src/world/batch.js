// 障害物や貝がらを、種類ごとに 1 回の命令でまとめて描く。
//
// 呼び出し側は約束どおり root (Object3D) を好きに動かすだけでよい。
// 中に入れた Stamp が、描く直前の行列計算のときに自分の位置をまとめ役 (Batch) へ書きこむ。
import * as THREE from 'three';

const batches = new WeakMap(); // scene → Map(key → Batch)
let info = null;
export const setRenderer = (renderer) => { info = renderer?.info ?? null; };
const frame = () => (info ? info.render.frame : -1);

class Batch extends THREE.InstancedMesh {
  constructor(geometry, material, options) {
    super(geometry, material, 16);
    this.frustumCulled = false;
    this.matrixAutoUpdate = false;
    this.castShadow = !!options.cast;
    this.receiveShadow = !!options.receive;
    this.renderOrder = options.order || 0;
    if (options.depth) this.customDepthMaterial = options.depth;
    this.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.count = 0;
    this.stamp = -2;
  }

  begin() {
    const f = frame();
    if (this.stamp === f) return;
    this.stamp = f;
    this.count = 0;
    this.visible = false;
  }

  updateMatrixWorld() {
    this.begin();
  }

  push(matrix) {
    this.begin();
    if (this.count === this.instanceMatrix.count) {
      const old = this.instanceMatrix;
      this.dispatchEvent({ type: 'dispose' }); // 小さいほうの GPU バッファを捨てる
      this.instanceMatrix = new THREE.InstancedBufferAttribute(new Float32Array(old.array.length * 2), 16);
      this.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      this.instanceMatrix.array.set(old.array);
    }
    matrix.toArray(this.instanceMatrix.array, this.count * 16);
    this.count += 1;
    this.visible = true;
    this.instanceMatrix.needsUpdate = true;
  }
}

/** まとめ描きに参加する 1 個。source = { key, geometry, material, cast, receive, order } */
export class Stamp extends THREE.Object3D {
  constructor(source) {
    super();
    this.source = source;
    this.scene = null;
    this.batch = null;
  }

  updateMatrixWorld(force) {
    super.updateMatrixWorld(force);
    let top = this;
    while (top) {
      if (!top.visible) return;
      if (!top.parent) break;
      top = top.parent;
    }
    if (!top.isScene) return;
    if (top !== this.scene) {
      this.scene = top;
      this.batch = batchOf(top, this.source);
    }
    this.batch.push(this.matrixWorld);
  }
}

function batchOf(scene, source) {
  let map = batches.get(scene);
  if (!map) batches.set(scene, (map = new Map()));
  let b = map.get(source.key);
  if (!b) {
    b = new Batch(source.geometry, source.material, source);
    map.set(source.key, b);
    scene.add(b);
  }
  return b;
}

/** scene に作ったまとめ役を片づける */
export function dropBatches(scene) {
  const map = batches.get(scene);
  if (!map) return;
  for (const b of map.values()) {
    b.removeFromParent();
    b.dispose();
  }
  batches.delete(scene);
}
