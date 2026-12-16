import * as THREE from 'three';

export class StudioFormatError extends Error {
  constructor(message) {
    super(message);
    this.name = 'StudioFormatError';
  }
}

// Report truncated arrays and malformed JSON the same way as unsupported GLB.
export function studioMesh(bytes) {
  try { return decodeMesh(bytes); }
  catch { throw new StudioFormatError('Unsupported studio mesh'); }
}

// Read only the four packed arrays written by tools/triposr/item.py.
// Never pass local scene metadata, resource paths or extensions to GLTFLoader.
function decodeMesh(bytes) {
  function check(ok) {
    if (!ok) throw new Error('Unsupported studio mesh');
  }
  const data = new DataView(bytes);
  const word = offset => data.getUint32(offset, true);
  check(word(0) === 0x46546c67 && word(4) === 2 && word(8) === bytes.byteLength);
  check(word(16) === 0x4e4f534a && word(12) <= 65536);
  const bin = 28 + word(12);
  check(bin % 4 === 0 && word(bin - 4) === 0x004e4942 && bin + word(bin - 8) === bytes.byteLength);
  const doc = JSON.parse(new TextDecoder().decode(new Uint8Array(bytes, 20, word(12))));
  check(doc.asset.version === '2.0' && doc.meshes.length === 1 && doc.buffers.length === 1);
  check(doc.buffers[0].uri === undefined && !doc.images && !doc.extensionsRequired);
  const [part] = doc.meshes[0].primitives;
  check(doc.meshes[0].primitives.length === 1 && part.mode === 4);
  function array(id, type, component, ArrayType, size, limit) {
    check(Number.isInteger(id));
    const a = doc.accessors[id];
    const view = doc.bufferViews[a.bufferView];
    check(a.type === type && a.componentType === component && !a.sparse &&
      !a.byteOffset && !view.byteStride && view.buffer === 0);
    check(Number.isInteger(a.count) && a.count > 0 && a.count <= limit);
    const offset = view.byteOffset ?? 0;
    check(Number.isInteger(offset) && offset >= 0 && offset % 4 === 0);
    check(view.byteLength === a.count * size * ArrayType.BYTES_PER_ELEMENT);
    return new ArrayType(bytes, bin + offset, a.count * size);
  }
  const attrs = part.attributes;
  const pos = array(attrs.POSITION, 'VEC3', 5126, Float32Array, 3, 150000);
  const normal = array(attrs.NORMAL, 'VEC3', 5126, Float32Array, 3, 150000);
  const color = array(attrs.COLOR_0, 'VEC4', 5121, Uint8Array, 4, 150000);
  const index = array(part.indices, 'SCALAR', 5125, Uint32Array, 1, 900000);
  const count = pos.length / 3;
  check(normal.length === pos.length && color.length === count * 4 && index.length % 3 === 0);
  check(index.every(i => i < count) && pos.every(v => Math.abs(v) <= 10) &&
    normal.every(v => Math.abs(v) <= 1.01) && doc.accessors[attrs.COLOR_0].normalized === true);
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geometry.setAttribute('normal', new THREE.BufferAttribute(normal, 3));
  geometry.setAttribute('color', new THREE.BufferAttribute(color, 4, true));
  geometry.setIndex(new THREE.BufferAttribute(index, 1));
  geometry.computeBoundingSphere();
  check(geometry.boundingSphere.radius > 0.001);
  return new THREE.Mesh(geometry);
}
