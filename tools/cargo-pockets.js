import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';

const pocketsByPart = new WeakMap();

// Keep each pouch on its thigh as the skeleton moves. Locate the outer seam
// on the fitted mesh, including the body morph, once per change of outfit.
export function fitPockets(part, active, color) {
  const jeans = part.getObjectByProperty('isSkinnedMesh', true);
  if (!jeans) return;
  let pockets = pocketsByPart.get(part);
  if (!active) {
    for (const pocket of pockets || []) pocket.visible = false;
    return;
  }
  part.updateWorldMatrix(true, true);
  const { position, skinIndex } = jeans.geometry.attributes;
  const pt = new THREE.Vector3();
  if (!pockets) {
    pockets = [-1, 1].map(side => {
      let anchor = 0, best = Infinity;
      for (let i = 0; i < position.count; i++) {
        pt.fromBufferAttribute(position, i);
        const d = (pt.x * side - 0.196) ** 2 + (pt.y - 0.63) ** 2 + (pt.z - 0.052) ** 2;
        if (d < best) { anchor = i; best = d; }
      }
      const pouch = new THREE.Group();
      pouch.name = 'cargo-pocket';
      pouch.userData.anchor = anchor;
      const box = (w, h, depth, x, y, z, radius) => {
        const mesh = new THREE.Mesh(new RoundedBoxGeometry(w, h, depth, 2, radius),
          new THREE.MeshStandardMaterial({ roughness: 0.86 }));
        mesh.position.set(side*x, y, z);
        mesh.castShadow = mesh.receiveShadow = true;
        mesh.userData.pocket = true;
        pouch.add(mesh);
      };
      box(0.046, 0.137, 0.124, -0.005, 0, 0, 0.011);
      box(0.018, 0.043, 0.13, 0.015, 0.052, 0, 0.006);
      box(0.006, 0.03, 0.018, 0.025, 0.035, 0.03, 0.002);
      jeans.skeleton.bones[skinIndex.getX(anchor)].add(pouch);
      return pouch;
    });
    pocketsByPart.set(part, pockets);
  }
  for (const pouch of pockets) {
    pouch.visible = true;
    jeans.getVertexPosition(pouch.userData.anchor, pt);
    pouch.position.copy(pouch.parent.worldToLocal(jeans.localToWorld(pt)));
    pouch.quaternion.copy(pouch.parent.getWorldQuaternion(new THREE.Quaternion()))
      .invert().multiply(jeans.getWorldQuaternion(new THREE.Quaternion()));
    const [bag, flap, tab] = pouch.children;
    bag.material.color.set(color || '#424635');
    flap.material.color.copy(bag.material.color).multiplyScalar(0.68);
    tab.material.color.setHex(0xe99949);
  }
}
