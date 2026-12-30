// くねくね曲がる足。まっすぐ上 (+y) へのびた 1 本の形を、つながった骨で曲げる。
import * as THREE from 'three';

/** geo の y = 0〜先 を joints 個の骨に分ける。骨の rotation.x をマイナスにすると、先が うしろ (吸盤と反対) へ まく */
export function createLimb(geo, material, joints = 9) {
  geo.computeBoundingBox();
  const length = geo.boundingBox.max.y;
  const step = length / joints;
  if (!geo.attributes.skinIndex) {
    const { position } = geo.attributes;
    const index = new Uint16Array(position.count * 4);
    const weight = new Float32Array(position.count * 4);
    for (let i = 0; i < position.count; i++) {
      const at = Math.min(joints - 1, Math.max(0, position.getY(i) / step - 0.5));
      const k = Math.floor(at);
      index.set([k, Math.min(joints - 1, k + 1), 0, 0], i * 4);
      weight.set([1 - (at - k), at - k, 0, 0], i * 4);
    }
    geo.setAttribute('skinIndex', new THREE.BufferAttribute(index, 4));
    geo.setAttribute('skinWeight', new THREE.BufferAttribute(weight, 4));
  }
  const root = new THREE.SkinnedMesh(geo, material);
  root.rotation.order = 'YXZ';
  root.castShadow = root.receiveShadow = true;
  root.frustumCulled = false;
  const bones = Array.from({ length: joints }, (_, i) => {
    const b = new THREE.Bone();
    b.position.y = i ? step : 0;
    return b;
  });
  bones.forEach((b, i) => (i ? bones[i - 1] : root).add(b));
  root.bind(new THREE.Skeleton(bones, bones.map((_, i) => new THREE.Matrix4().makeTranslation(0, -i * step, 0))), new THREE.Matrix4());
  return { root, bones, dispose: () => root.skeleton.dispose() };
}
