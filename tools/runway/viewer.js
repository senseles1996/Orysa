// Build with esbuild tools/runway/viewer.js --bundle --minify --format=esm --outfile=static/runway-3d.js
import { Scene, OrthographicCamera, WebGLRenderer, MeshBasicMaterial, SRGBColorSpace } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

import { software } from './software.js';

export function viewer(version) {
  const canvas = document.createElement('canvas');
  const context = canvas.getContext('webgl2', { alpha: true, antialias: true });
  const cpu = context ? null : software(canvas);
  const renderer = context && new WebGLRenderer({canvas, context, alpha:true, antialias:true});
  const height = Math.min(1536, Math.round(innerHeight * Math.min(devicePixelRatio, 2) * 1.4 / 3) * 3);
  renderer?.setSize(height / 3, height, false);
  const camera = new OrthographicCamera(-1/6, 1/6, 1, 0, .01, 5);
  camera.position.z = 2;
  const scene = new Scene(), cache = new Map(), loader = new GLTFLoader();
  let mesh, target, sequence = 0;
  function render() {
    if (mesh && !context?.isContextLost()) {
      if (cpu) cpu(mesh);
      else renderer.render(scene, camera);
      target.classList.add('live');
    }
  }
  canvas.addEventListener('webglcontextlost', () => target?.classList.remove('live'));
  canvas.addEventListener('webglcontextrestored', render);
  function load(sheet) {
    if (!cache.has(sheet)) {
      const url = '/static/models/runway-' + sheet + '.glb?v=' + version;
      const job = loader.loadAsync(url).then(gltf => {
        const looks = new Map();
        gltf.scene.traverse(object => {
          if (!object.isMesh) return;
          // Studio illumination is baked into the UVs.
          const map = object.material.map;
          map.colorSpace = SRGBColorSpace;
          if (renderer) map.anisotropy = Math.min(4, renderer.capabilities.getMaxAnisotropy());
          object.material = new MeshBasicMaterial({map});
          object.userData.base = object.geometry.attributes.position.array.slice();
          looks.set(object.name, object);
        });
        return looks;
      }).catch(error => { cache.delete(sheet); throw error; });
      cache.set(sheet, job);
    }
    return cache.get(sheet);
  }
  return {
    async select(button, index) {
      const turn = ++sequence;
      target?.classList.remove('live');
      target = button;
      if (mesh) scene.remove(mesh);
      mesh = null;
      canvas.remove();
      const objects = await load(Math.floor(index / 3));
      if (turn !== sequence) return;
      mesh = objects.get('Look' + (index+1));
      if (!mesh) throw Error('Look missing');
      mesh.rotation.y = 0;
      mesh.geometry.attributes.position.array.set(mesh.userData.base);
      mesh.geometry.attributes.position.needsUpdate = true;
      scene.add(mesh);
      button.append(canvas);
      render();
    },
    dispose() {
      sequence++;
      for (const job of cache.values()) job.then(models => {
        for (const model of models.values()) {
          model.geometry.dispose();
          model.material.map.dispose();
          model.material.dispose();
        }
      }).catch(()=>{});
      cache.clear();
      mesh = target = null;
      renderer?.dispose();
      canvas.remove();
    },
    turn(angle) {
      if (!mesh || angle === mesh.rotation.y) return;
      mesh.rotation.y = angle;
      render();
    },
    // Fit preview is local. Blend garment volume across hems, preserving the head.
    fit(sizes) {
      if (!mesh) return;
      if (!mesh.userData.fitted && sizes.every(s=>!s)) return;
      mesh.userData.fitted = sizes.some(s=>s!==0);
      const attr = mesh.geometry.attributes.position, base = mesh.userData.base;
      const blend = (y, at) => Math.min(1, Math.max(0, (y-at)*18+.5));
      for (let k=0; k<attr.count; k++) {
        const y = base[3*k+1];
        const hem = blend(y,.5), ankle = blend(y,.09);
        const gain = sizes[0]*hem*(1-blend(y,.84)) + sizes[1]*(ankle-hem) + sizes[2]*(1-ankle);
        attr.setX(k, base[3*k]*(1+gain));
        attr.setZ(k, base[3*k+2]*(1+gain));
      }
      attr.needsUpdate = true;
      render();
    }
  };
}
