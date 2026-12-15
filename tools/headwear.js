import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';

// Both bodies share a skeleton but have different eye heights. Resolve the
// optical centre after morphing, in head space, so yaw is applied only once.
export function eyeLandmarks(body) {
  const iris = body.getObjectsByProperty('isSkinnedMesh', true)
    .find(o => o.material.name === 'Iris');
  if (!iris) return;
  body.updateWorldMatrix(true, true);
  iris.computeBoundingBox();
  const center = iris.boundingBox.getCenter(new THREE.Vector3());
  return { center: iris.localToWorld(center), width: iris.boundingBox.getSize(new THREE.Vector3()).x };
}

export function fitHeadwear(eyes, accessory, cfg) {
  const head = accessory.parent;
  accessory.position.copy(head.worldToLocal(eyes.center.clone()));
  const width = eyes.width / 0.07;
  const length = THREE.MathUtils.clamp(Number(cfg.face_length) || 1, 0.85, 1.15);
  // Hair volume changes less than the face when narrowing the jaw.
  const rigid = cfg.accessory === 'headphones' || cfg.accessory === 'cap';
  accessory.scale.set(rigid ? Math.max(width, 0.98) : width,
    rigid ? Math.max(length, 0.98) : length, cfg.body === 'female' ? 1 : 1.07);
}

export function makeHeadwear(kind, color) {
  const root = new THREE.Group();
  root.name = 'headwear';
  const finish = (color, roughness, metalness = 0) =>
    new THREE.MeshStandardMaterial({color, roughness, metalness});
  const shell = finish(color, kind === 'cap' ? 0.83 : 0.26);
  root.userData.shell = shell;
  const trim = finish(0xe4b572, 0.28, 0.68);
  const add = (geo, mat, x=0, y=0, z=0) => {
    const m = new THREE.Mesh(geo, mat);
    m.position.set(x,y,z);
    m.castShadow = !mat.transparent;
    root.add(m);
    return m;
  };
  const line = (points, radius, mat, closed=false) => {
    const path = new THREE.CatmullRomCurve3(points.map(p => new THREE.Vector3(...p)), closed);
    return add(new THREE.TubeGeometry(path, closed ? 48 : 24, radius, 8, closed), mat);
  };
  const sides = [-1, 1];
  if (kind === 'glasses' || kind === 'sunglasses') {
    const sun = kind === 'sunglasses';
    const glass = new THREE.MeshPhysicalMaterial({color: sun ? 0x151122 : 0xd5f1ff,
      roughness: 0.12, clearcoat: 1, transparent: true, opacity: sun ? 0.92 : 0.13,
      depthWrite: false, side: THREE.DoubleSide});
    const a = sun ? 0.030 : 0.027, b = sun ? 0.022 : 0.023;
    const curve = t => Math.sign(t) * Math.pow(Math.abs(t), sun ? 0.62 : 0.91);
    for (const side of sides) {
      const outline = Array.from({length: 48}, (_,i) => {
        const t = i * Math.PI / 24;
        return [side*(a+0.0055) + a*curve(Math.cos(t)), b*curve(Math.sin(t)), 0.017];
      });
      line(outline, sun ? 0.0034 : 0.002, shell, true);
      const shape = new THREE.Shape(outline.map(([x,y]) => new THREE.Vector2(x,y)));
      add(new THREE.ShapeGeometry(shape), glass, 0,0,0.017);
      const edge = side*(2*a+0.0055);
      line([[edge,0.008,0.017],[side*0.072,0.008,0.012],
        [side*0.077,0.005,-0.069],[side*0.075,-0.014,-0.093]],0.0025,shell);
      add(new THREE.SphereGeometry(0.003,12,8),trim,edge,0.008,0.019);
    }
    line([[-0.009,0.008,0.017],[0,0.011,0.019],[0.009,0.008,0.017]],0.002,trim);
  } else if (kind === 'earrings' || kind === 'necklace') {
    // Coordinates are in metres relative to the eye line, as for glasses.
    shell.roughness = 0.19;
    shell.metalness = 0.22;
    shell.flatShading = true;
    const pendant = (x, y, z, radius) => {
      const gem = add(new THREE.IcosahedronGeometry(radius, 0), shell, x, y, z);
      gem.scale.set(1, 1.48, 0.65);
      const bezel = add(new THREE.TorusGeometry(radius, 0.0016, 8, 32), trim, x, y, z);
      bezel.scale.y = 1.48;
      add(new THREE.TorusGeometry(0.0036, 0.0013, 8, 16), trim,
        x, y + radius * 1.48 + 0.0036, z);
    };
    if (kind === 'earrings') {
      for (const side of sides) {
        const x = side * 0.081;
        add(new THREE.SphereGeometry(0.006, 16, 10), trim, x, -0.039, -0.067);
        add(new THREE.SphereGeometry(0.0045, 12, 8), shell, x, -0.039, -0.063);
        pendant(x, -0.065, -0.067, 0.0105);
      }
    } else {
      // Only the front arc is visible. The ends curve back around the neck.
      line([[-0.067,-0.081,-0.052],[-0.056,-0.105,-0.010],
        [-0.032,-0.121,0.015],[0,-0.130,0.023],[0.032,-0.121,0.015],
        [0.056,-0.105,-0.010],[0.067,-0.081,-0.052]], 0.0021, trim);
      for (const side of sides) {
        add(new THREE.SphereGeometry(0.004, 12, 8), trim, side * 0.032, -0.121, 0.015);
      }
      pendant(0, -0.155, 0.023, 0.0125);
    }
  } else if (kind === 'cap') {
    const thread = finish(0xffe2b6,0.78);
    const crown = add(new THREE.SphereGeometry(1,48,24,0,2*Math.PI,0,Math.PI/2),
      shell,0,0.043,-0.086);
    crown.scale.set(0.098,0.089,0.118);
    const band = add(new THREE.CylinderGeometry(1,1,0.012,48,true),shell,0,0.037,-0.086);
    band.scale.set(0.098,1,0.118);
    const visor = new THREE.CylinderGeometry(0.085,0.085,0.005,64,1,false);
    const pos = visor.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      pos.setY(i, pos.getY(i) - 0.015 * (pos.getX(i)/0.085)**2);
    }
    visor.computeVertexNormals();
    const bill = add(visor,shell,0,0.037,0.021);
    bill.scale.z = 0.80;
    bill.rotation.x = 0.23;
    for (const side of sides) {
      line(Array.from({length: 13}, (_,i) => {
        const t = i * Math.PI/24;
        return [side*0.070*Math.cos(t),0.043+0.089*Math.sin(t),-0.086+0.084*Math.cos(t)];
      }),0.0009,thread);
    }
    add(new THREE.SphereGeometry(0.007,16,10),shell,0,0.132,-0.086);
    line([[-0.015,0.062,0.029],[0,0.079,0.022],[0.015,0.062,0.029],
      [0,0.053,0.031]],0.0026,thread,true);
  } else if (kind === 'headphones') {
    const pad = finish(0x171420,0.72);
    const arch = add(new THREE.TorusGeometry(0.101,0.008,12,56,Math.PI),
      shell,0,0.003,-0.082);
    arch.scale.set(1,1.23,2);
    for (const side of sides) {
      const cup = (radius, depth, x, material) => {
        const disc = add(new THREE.CylinderGeometry(radius,radius,depth,40),
          material,side*x,-0.014,-0.082);
        disc.rotation.z = Math.PI/2;
        disc.scale.x = 1.12;
      };
      const cushion = add(new THREE.TorusGeometry(0.032,0.011,12,40),pad,
        side*0.085,-0.014,-0.082);
      cushion.rotation.y = Math.PI/2;
      cushion.scale.y = 1.14;
      cup(0.037,0.012,0.093,pad);
      cup(0.038,0.021,0.104,shell);
      cup(0.03,0.003,0.115,trim);
      cup(0.027,0.004,0.117,shell);
      for (let k = -1; k <= 1; k++) {
        add(new RoundedBoxGeometry(0.003,k ? 0.013 : 0.025,0.003,2,0.001),
          trim,side*0.119,-0.014,-0.082+k*0.007);
      }
      add(new RoundedBoxGeometry(0.015,0.047,0.021,2,0.004),trim,side*0.101,0.025,-0.082);
    }
  }
  return root;
}
