// Transfer the front and back of an upright TripoSR export onto the fitted
// jacket. Keep the template's seams, morph targets and joint weights intact.
import * as THREE from 'three';
import { StudioFormatError } from './studio-mesh.js';

export function fitStudioJacket(template, source) {
  const size = 64;
  const planes = [new Array(size * size), new Array(size * size)];
  const box = new THREE.Box3().setFromObject(source, true);
  const extent = box.getSize(new THREE.Vector3());
  if (Math.min(...extent.toArray()) < 0.001) throw new StudioFormatError('Empty garment');
  const point = new THREE.Vector3();
  source.traverse(mesh => {
    if (!mesh.isMesh) return;
    const {position, color} = mesh.geometry.attributes;
    if (!color) throw new StudioFormatError('Missing garment colours');
    for (let i = 0; i < position.count; i++) {
      point.fromBufferAttribute(position, i).applyMatrix4(mesh.matrixWorld).sub(box.min).divide(extent);
      // Studio exports face -Z. Match the half turn used in the marketplace.
      const x = Math.round((1 - point.x) * (size - 1));
      const y = Math.round(point.y * (size - 1));
      const side = point.z < 0.5 ? 0 : 1;
      const depth = Math.abs(point.z - 0.5);
      const index = y * size + x;
      if (!planes[side][index] || planes[side][index].depth < depth) {
        planes[side][index] = {depth, r:color.getX(i), g:color.getY(i), b:color.getZ(i)};
      }
    }
  });
  // Fill projection holes from the nearest occupied cells in linear time.
  for (const plane of planes) {
    const queue = [];
    plane.forEach((v, i) => queue.push(i));
    if (!queue.length) throw new StudioFormatError('Incomplete garment');
    for (let i = 0; i < queue.length; i++) {
      const k = queue[i];
      for (const next of [k-size, k+size, k-1, k+1]) {
        if (next < 0 || next >= plane.length || plane[next] ||
            Math.abs(next % size - k % size) > 1) continue;
        plane[next] = plane[k];
        queue.push(next);
      }
    }
  }
  template.traverse(mesh => {
    if (!mesh.isSkinnedMesh) return;
    const geo = mesh.geometry;
    const {position, normal} = geo.attributes;
    const colors = new THREE.BufferAttribute(new Float32Array(position.count * 3), 3);
    const clamp = v => THREE.MathUtils.clamp(v, 0, 1);
    for (let i = 0; i < position.count; i++) {
      point.fromBufferAttribute(position, i);
      // Bend the straight sleeves of the scan into the rig's rest pose.
      const arm = THREE.MathUtils.smoothstep(Math.abs(point.x), .15, .32);
      const along = clamp((Math.abs(point.x) - .17) / .30);
      const u = THREE.MathUtils.lerp(point.x * 1.6, Math.sign(point.x) * (.27 + .15 * along), arm);
      const v = THREE.MathUtils.lerp((point.y - .80) / .66, .81 - .74 * along, arm);
      const x = Math.round(clamp(.5 + u) * (size-1));
      const y = Math.round(clamp(v) * (size-1));
      const plane = planes[normal.getZ(i) >= 0 ? 0 : 1];
      const sample = plane[y * size + x];
      colors.setXYZ(i, sample.r, sample.g, sample.b);
      // Keep depth relief small and outward to avoid cutting into the body.
      const ease = .004 + .018 * sample.depth;
      position.setXYZ(i, point.x + normal.getX(i)*ease, point.y + normal.getY(i)*ease,
        point.z + normal.getZ(i)*ease);
    }
    geo.setAttribute('color', colors);
    position.needsUpdate = true;
    geo.computeVertexNormals();
    const mat = mesh.material;
    mat.vertexColors = true;
    mat.color.set(0xffffff);
    mat.userData.printStyle.value = 0;
    mat.needsUpdate = true;
  });
}
