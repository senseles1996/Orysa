// The two bundled MakeHuman bodies have blink targets but no jaw joint.
// Calibrated bind-space landmarks (metres) and lower arch vertex ranges,
// including the UV duplicates along the lip seam. Asset-specific by design.
const profiles = {
  female: {
    counts: {Skin:10533, Teeth:4139, Tongue:245},
    lipY: 1.430, hingeZ: .045, lowerLip: 1520, teeth: [488, 915, 1409, 1846, 3000],
    seam: new Set([898,1512,1513,1514,1516,1517,1518,1520,1521,1522,1524,
      1559,1560,1561,1562,1563,1564,1565,1566,1567,1569,1576,1577,1578,
      1592,1593,1595,1596,1678,1679,1685,1686,1687,1688])
  },
  male: {
    counts: {Skin:10548, Teeth:4126, Tongue:237},
    lipY: 1.540, hingeZ: .056, lowerLip: 596, teeth: [485, 917, 1404, 1840, 2993],
    seam: new Set([589,590,592,593,594,595,596,597,598,599,600,601,616,
      617,618,619,624,625,627,1445,1446,1448,1449,1450,1487,1488,1489,1490,1492])
  }
};

// Exact solution of a critically damped spring with a piecewise constant
// target. Voice samples and display frames arrive at independent rates.
export function spring(frequency) {
  let value = 0, velocity = 0;
  return (target, dt) => {
    const delta = value - target;
    const b = velocity + frequency * delta;
    const decay = Math.exp(-frequency * dt);
    velocity = (velocity - frequency * b * dt) * decay;
    value = target + (delta + b * dt) * decay;
    if (!target && value < .0001 && Math.abs(velocity) < .001) velocity = value = 0;
    return value;
  };
}

function smooth(x) {
  x = Math.max(0, Math.min(1, x));
  return x * x * (3 - 2 * x);
}

function weight(profile, part, i, x, y, z) {
  if (part === 'Teeth') {
    const [a,b,c,d,e] = profile.teeth;
    return i < a || (i >= b && i < c) || (i >= d && i < e) ? 1 : 0;
  }
  if (part === 'Tongue') return .78;
  const below = profile.lipY - y;
  if (below < -.012 || below > .070) return 0;
  // At rest both lips touch, so height alone cannot distinguish them.
  const centre = 1 - smooth((Math.abs(x) - .008) / .014);
  const lip = centre * smooth((z - profile.hingeZ - .071) / .014);
  const lower = below > .003 || profile.seam.has(i);
  const cheek = smooth((below + .011) / .032);
  const mask = smooth((z - profile.hingeZ) / .046) *
    (1 - smooth((below - .044) / .026)) * (1 - smooth((Math.abs(x) - .036) / .038));
  return mask * (cheek * (1 - lip) + (lower ? 1 : 0) * lip);
}

// Bake a single relative morph before the first GPU upload. No per-frame
// vertex writes, no changes to the neutral face or its existing blink shapes.
export function speechMorph(mesh, body) {
  const profile = profiles[body], part = mesh.material?.name;
  const g = mesh.geometry, targets = g?.morphAttributes;
  if (!profile || !g?.morphTargetsRelative || !targets.position || !targets.normal ||
      mesh.morphTargetDictionary?.jawOpen !== undefined) return;
  const pos = g.attributes.position;
  if (pos.count !== profile.counts[part]) return;
  if (part === 'Skin' && Math.abs(pos.getY(profile.lowerLip) - profile.lipY) > .001) return;
  const offsets = pos.clone(), normals = pos.clone();
  const c = Math.cos(.115), s = Math.sin(.115);
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    const w = weight(profile, part, i, x, y, z);
    const dy = y - (profile.lipY + .032), dz = z - profile.hingeZ;
    offsets.setXYZ(i, 0, w * ((c - 1) * dy - s * dz), w * (s * dy + (c - 1) * dz));
    const ny = g.attributes.normal.getY(i), nz = g.attributes.normal.getZ(i);
    normals.setXYZ(i, 0, w * ((c - 1) * ny - s * nz), w * (s * ny + (c - 1) * nz));
  }
  offsets.name = 'jawOpen';
  mesh.morphTargetDictionary.jawOpen = targets.position.length;
  targets.position.push(offsets);
  targets.normal.push(normals);
  mesh.morphTargetInfluences.push(0);
}
