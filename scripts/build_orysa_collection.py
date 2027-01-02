"""Build original Orysa shelf props as self-contained glTF 2.0 binaries.

    python3 scripts/build_orysa_collection.py --output assets3d/atelier

Shapes are designed in centimetres, exported in metres, Y up and +Z facing
the player. Each file has a floor pivot at (0, 0, 0). Load one LOD at a
time. No texture downloads, proprietary extensions or third-party packages.
"""
import argparse
import hashlib
import json
import math
import struct
from pathlib import Path

TAU = math.tau
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
VERSION = "1.0.0"

# Studio swatches are specified in sRGB. glTF factors are linear.
SWATCHES = {
    "Champagne brass": ("f5b95f", .86, .26),
    "Midnight lacquer": ("143054", .20, .26),
    "Porcelain": ("fcebd0", .05, .33),
    "Lagoon enamel": ("109797", .30, .24),
    "Vermilion": ("e04e39", .20, .29),
    "Honey light": ("ffda86", .08, .30),
}
GOLD, BLUE, IVORY, JADE, RED, LIGHT = SWATCHES


def material(key):
    color, metal, rough = SWATCHES[key]
    rgb = (c / 255 for c in bytes.fromhex(color))
    linear = [round(c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4, 6) for c in rgb]
    result = {"name": key, "pbrMetallicRoughness": {
        "baseColorFactor": [*linear, 1], "metallicFactor": metal, "roughnessFactor": rough}}
    if key == LIGHT:
        result["emissiveFactor"] = [1, .53, .14]
    return result


def plus(a, b):
    return tuple(x+y for x, y in zip(a, b))


def minus(a, b):
    return tuple(x-y for x, y in zip(a, b))


def mul(a, k):
    return tuple(x*k for x in a)


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y*w-z*v, z*u-x*w, x*v-y*u


def unit(v):
    return mul(v, 1/math.hypot(*v))


def basis(axis, across):
    """Right-handed orthonormal frame whose local Y is the revolution axis."""
    y = unit(axis)
    z = unit(cross(across, y))
    return cross(y, z), y, z


def radial(x, z, angle):
    return plus(mul(x, math.cos(angle)), mul(z, math.sin(angle)))


def polar(r, y, a):
    return r*math.sin(a), y, r*math.cos(a)


def circle(steps):
    return [i*TAU/steps for i in range(steps)]


def cubic(points, n):
    a, b, c, d = points
    for i in range(n+1):
        t, u = i/n, 1-i/n
        yield tuple(p*u**3 + 3*q*u*u*t + 3*r*u*t*t + s*t**3
                    for p, q, r, s in zip(a, b, c, d))


class Batch:
    """A single indexed primitive per material. Keep crease splits in the normals."""
    def __init__(self):
        self.vertices = {}
        self.positions = []
        self.normals = []
        self.indices = []

    def vertex(self, p, normal):
        # Quantize before computing bounds, including negative and tiny values.
        p = struct.unpack("<3f", struct.pack("<3f", *(round(v*.01, 8) for v in p)))
        n = tuple(round(v, 6) for v in normal)
        key = p, n
        if key not in self.vertices:
            self.vertices[key] = len(self.positions)
            self.positions.append(p)
            self.normals.append(n)
        return self.vertices[key]


class Model:
    def __init__(self, lod):
        self.lod = lod
        self.sides = self.quality(40, 16)
        self.parts = {}

    def quality(self, detailed, distant):
        return distant if self.lod else detailed

    def surface(self, key, rows, closed=False, hard=False, wrap=True):
        """Join cyclic rows. A collapsed end row produces a fan, never slivers."""
        count = len(rows[0])
        triangles, normals = [], {}
        for i in range(len(rows) if closed else len(rows)-1):
            first, second = rows[i], rows[(i+1) % len(rows)]
            for j in range(count if wrap else count-1):
                k = (j+1) % count
                a, b, c, d = first[j], second[j], first[k], second[k]
                for face in ((a, b, c), (c, b, d)):
                    p, q, r = face
                    vector = cross(minus(q, p), minus(r, p))
                    if math.hypot(*vector) < 1e-9:
                        continue
                    normal = unit(vector)
                    triangles.append((face, normal))
                    if not hard:
                        for v in face:
                            normals[v] = plus(normals.get(v, (0, 0, 0)), normal)
        batch = self.parts.setdefault(key, Batch())
        normals = {p: unit(n) for p, n in normals.items()}
        for face, normal in triangles:
            batch.indices.extend(batch.vertex(v, normal if hard else normals[v]) for v in face)

    def turn(self, key, profile, center=(0, 0, 0), axis=Y, across=X,
             sides=None, closed=False, section=None, hard=False):
        """Lathe (radius, height) profile or loft a custom clockwise section."""
        x, y, z = basis(axis, across)
        if section is None:
            section = [(math.cos(a), math.sin(a)) for a in circle(sides or self.sides)]
        directions = [plus(mul(x, u), mul(z, v)) for u, v in section]
        rows = []
        for r, h in profile:
            origin = plus(center, mul(y, h))
            rows.append([plus(origin, mul(d, r)) for d in directions])
        self.surface(key, rows, closed, hard)

    def disk(self, key, center, radius, height, bevel, axis=Y, sides=None, across=X):
        r, h, b = radius, height/2, bevel
        edge = [(0, -h), (r-b, -h), (r, b-h), (r, h-b), (r-b, h), (0, h)]
        if self.lod and b < .24:
            edge = [(0, -h), (r, -h), (r, h), (0, h)]
        self.turn(key, edge, center, axis, across, sides)

    def ring(self, key, center, radius, wire, axis=Y, across=X, sides=None):
        profile = [(radius+wire*math.cos(a), wire*math.sin(a))
                   for a in circle(self.quality(8, 4))]
        self.turn(key, profile, center, axis, across, sides, closed=True)

    def ellipsoid(self, key, center, radius, axis=Y, across=X, sides=None, rings=None):
        rx, ry, rz = radius
        angles = circle(sides or self.quality(16, 8))
        section = [(rx*math.cos(a), rz*math.sin(a)) for a in angles]
        n = rings or self.quality(8, 4)
        profile = [(0, -ry)] + [(math.sin(i*math.pi/n), -ry*math.cos(i*math.pi/n))
                                 for i in range(1, n)] + [(0, ry)]
        self.turn(key, profile, center, axis, across, section=section)

    def tube(self, key, path, radius, across=Z, sides=None):
        """Sweep along a planar curve, including tangent-aligned end caps."""
        rows = []
        angles = circle(sides or self.quality(10, 5))
        for i, p in enumerate(path):
            tangent = minus(path[min(i+1, len(path)-1)], path[max(0, i-1)])
            x, _, z = basis(tangent, across)
            rows.append([plus(p, mul(radial(x, z, a), radius)) for a in angles])
        self.surface(key, [[path[0]]*len(angles), *rows, [path[-1]]*len(angles)])

    def rod(self, key, a, b, radius):
        delta = minus(b, a)
        across = X if abs(unit(delta)[0]) < .9 else Z
        self.tube(key, [a, b], radius, across, self.quality(8, 5))

    def star(self, center, size, rays=4):
        shape = []
        for i, a in enumerate(circle(2*rays)):
            length = size*(.40 if i % 2 else 1)
            shape.append((length*math.sin(a), -length*math.cos(a)))
        self.turn(GOLD, [(0, -.12*size), (.92, -.12*size), (1, 0), (.84, .09*size),
                         (0, .26*size)], center, Z, section=shape, hard=True)

    def base(self, r):
        self.turn(BLUE, [(0, 0), (r-.4, 0), (r, .30), (r, .70), (r-.25, .93),
                         (r-.8, 1.08), (r-.98, 1.78), (r-1.28, 2.0), (0, 2.0)])
        self.disk(GOLD, (0, .78, 0), r+.04, .27, .08)
        self.ring(GOLD, (0, 1.87, 0), r-1.14, .145)


def cup(m):
    """A deep, open cup with scrolled handles and a compass rose crest."""
    m.base(8.0)
    m.turn(GOLD, [(0, 1.90), (5.70, 1.90), (5.8, 2.15), (5.65, 2.43),
                  (4.2, 2.65), (3.2, 3.36), (2.7, 4.2), (2.32, 5.4),
                  (1.88, 7.5), (1.93, 9.0), (2.12, 9.8), (3.8, 11.4),
                  (4.0, 11.8), (3.95, 12.23), (0, 12.23)])
    m.ellipsoid(JADE, (0, 7.8, 0), (2.76, 2.38, 2.76), sides=m.sides)
    for h in (5.56, 10.0):
        m.ring(GOLD, (0, h, 0), 2.25, .30)
    # The gold shell curls inward to form the lip and the visible inner wall.
    m.turn(GOLD, [(0, 11.7), (3.50, 11.7), (4.40, 12.65), (5.95, 13.42),
                  (7.1, 14.6), (8.32, 17.25), (8.64, 21.8), (9.35, 24.87),
                  (9.65, 25.42), (9.61, 25.85), (9.31, 26.12), (9.0, 26.12),
                  (8.69, 25.80), (8.68, 25.39), (8.02, 22.06), (7.63, 17.70),
                  (6.46, 14.95), (4.60, 13.69), (2.1, 13.03), (0, 13.03)])
    m.turn(JADE, [(6.91, 14.30), (7.33, 14.68), (8.46, 17.25), (8.81, 21.75),
                  (9.51, 24.85), (9.26, 24.94), (8.48, 21.73), (8.21, 17.31),
                  (6.84, 14.65)], closed=True)
    for h, r in ((15.1, 7.53), (24.18, 9.36)):
        m.ring(GOLD, (0, h, 0), r, .145)
    if not m.lod:
        m.ring(GOLD, (0, 23.72, 0), 9.27, .065)
        for a in circle(18):
            m.ellipsoid(GOLD, polar(8.05, 16.35, a), (.20, .42, .20),
                        axis=(.4*math.sin(a), 1, .4*math.cos(a)), sides=8, rings=4)
    for side in (-1, 1):
        points = [(8.95, 23.45), (15.48, 29.52), (17.5, 21.14), (12.6, 18.18),
                  (10.83, 17.12), (9.43, 16.96), (7.81, 16.52)]
        points = [(side*x, y, 0) for x, y in points]
        path = [*cubic(points[:4], m.quality(17, 8)),
                *list(cubic(points[3:], m.quality(7, 3)))[1:]]
        m.tube(GOLD, path, .61)
        m.ellipsoid(GOLD, (side*9.12, 23.65, 0), (1.07, 1.08, 1.16))
        if not m.lod:
            curl = list(cubic([(side*15.27, 23.36, 0), (side*13.50, 26.36, 0),
                               (side*10.19, 23.32, 0), (side*12.25, 22.13, 0)], 11))
            m.tube(GOLD, curl, .27)
            m.ellipsoid(JADE, curl[-1], (.58, .58, .58), sides=10, rings=6)
    m.disk(GOLD, (0, 19.83, 8.71), 3.72, 1.09, .26, Z)
    m.disk(BLUE, (0, 19.83, 9.27), 3.29, .26, .09, Z)
    m.star((0, 19.83, 9.66), 2.87)
    m.ellipsoid(IVORY, (0, 19.83, 10.35), (.68, .68, .39))


def beacon(m):
    """A striped harbour beacon with a balustrade, lit lantern and domed roof."""
    m.base(10.55)
    m.disk(IVORY, (0, 2.16, 0), 8.45, .58, .22)
    m.disk(BLUE, (0, 2.93, 0), 6.69, 1.22, .20)
    for i, key in enumerate((IVORY, RED, IVORY, RED, IVORY)):
        h, r = 3.5 + 4.04*i, 6.0 - .48*i
        m.turn(key, [(0, h-.04), (r-.10, h-.04), (r, h+.06),
                     (r-.46, h+3.97), (r-.53, h+4.04), (0, h+4.04)])
    # Curved arch with its own inset timber door and brass knob.
    arch = [(math.cos(a), -.22-math.sin(a))
                         for a in (i*math.pi/10 for i in range(11))]
    arch = [(-1, 1.52), *reversed(arch), (1, 1.52)]
    for key, size, z in ((GOLD, 1.58, 5.78), (BLUE, 1.32, 6.05)):
        m.turn(key, [(0, -.48), (size-.10, -.48), (size, -.36), (size, .12),
                     (size-.10, .24), (0, .24)], (0, 5.62, z), Z, section=arch)
    m.ellipsoid(GOLD, (.76, 5.18, 6.34), (.23, .23, .23), sides=10, rings=5)
    for h, a in ((12.85, .36), (20.51, -.34)):
        axis = polar(1, .12, a)
        r = 6.0 - (h-3.5)*.48/4.04
        m.disk(GOLD, polar(r, h, a), 1.31, .46, .13, axis, m.quality(24, 12))
        m.disk(BLUE, polar(r+.23, h+.03, a), 1.02, .15, .05, axis, m.quality(24, 12))
        if not m.lod:
            m.disk(LIGHT, polar(r+.31, h+.04, a), .74, .11, .04, axis, 16)
    m.disk(BLUE, (0, 23.58, 0), 5.31, .90, .24)
    m.ring(GOLD, (0, 23.58, 0), 5.30, .17)
    m.disk(RED, (0, 24.57, 0), 3.46, 1.39, .18)
    m.disk(LIGHT, (0, 27.45, 0), 2.87, 4.82, .33)
    for a in circle(8):
        m.rod(BLUE, polar(3, 25.0, a), polar(3, 29.96, a), .175)
    for a in circle(m.quality(12, 8)):
        m.rod(GOLD, polar(4.89, 23.94, a), polar(4.89, 26.01, a), .092)
    m.ring(GOLD, (0, 26.02, 0), 4.89, .135)
    if not m.lod:
        m.ring(GOLD, (0, 25.02, 0), 4.89, .077)
        m.ring(GOLD, (0, 27.59, 0), 3.04, .115)
    m.turn(BLUE, [(0, 29.70), (4, 29.70), (4.4, 29.96), (4.27, 30.36),
                  (3.48, 30.70), (2.59, 31.68), (1.92, 32.24),
                  (.92, 32.53), (.61, 33.41), (0, 33.41)])
    m.ring(GOLD, (0, 30.15, 0), 4.27, .17)
    m.ellipsoid(GOLD, (0, 33.80, 0), (.88, .93, .88))


def orrery(m):
    """An illuminated pearl and two tilted planetary orbits on a turned foot."""
    m.base(9.5)
    m.turn(JADE, [(0, 1.95), (6.94, 1.95), (7.08, 2.34), (6.81, 2.63),
                  (5.18, 2.92), (3.23, 3.94), (2.29, 5.28), (2.32, 6.92),
                  (2.93, 7.20), (2.85, 7.97), (0, 7.97)])
    for h, r in ((2.57, 6.93), (5.47, 2.28), (6.86, 2.32), (7.78, 2.91)):
        m.ring(GOLD, (0, h, 0), r, .16)
    center = (0, 20, 0)
    m.ring(GOLD, center, 12.19, .48, Z, sides=m.quality(64, 28))
    m.ring(BLUE, center, 12.48, .175, Z, sides=m.quality(56, 24))
    if not m.lod:
        for a in circle(24):
            ray = (math.sin(a), math.cos(a), 0)
            m.ellipsoid(IVORY, plus(center, plus(mul(ray, 12.19), (0, 0, .45))),
                        (.16, .16, .12), sides=8, rings=4)
    axial = unit((-.37, 1, 0))
    for side in (-1, 1):
        knob = plus(center, mul(axial, 12.25*side))
        m.rod(GOLD, plus(center, mul(axial, 4.5*side)), knob, .16)
        m.ellipsoid(GOLD, knob, (.80, .80, .80))
        m.disk(JADE, plus(center, mul(axial, 5.51*side)), 2.23, .75, .2, axial)
    m.ellipsoid(LIGHT, center, (5.61, 5.61, 5.61), sides=m.sides, rings=m.sides//2)
    # The outer orbit is braced by the frame, the inner one by the axle.
    for normal, r, angle, color, size in (((-.39, 1, .27), 12.19, .37, JADE, 2.54),
                                          ((.92, .31, -.54), 9.22, 2.42, RED, 1.52)):
        x, _, z = basis(normal, X)
        m.ring(GOLD, center, r, .21, normal, sides=m.quality(56, 24))
        planet = plus(center, mul(radial(x, z, angle), r))
        m.ellipsoid(color, planet, (size, size, size), sides=m.quality(24, 12),
                    rings=m.quality(12, 6))
        if color == JADE:
            m.ring(GOLD, planet, size*1.33, .22, (.2, 1, -.32), sides=m.quality(24, 12))
    m.star((4.51, 31.32, .62), 2.08)


def airship(m):
    """A striped, ribbed dirigible scale model with a keel and tail propeller."""
    m.base(10.0)
    m.disk(GOLD, (0, 2.07, 0), 4.1, .47, .17)
    m.turn(GOLD, [(0, 2.18), (2.72, 2.18), (2.90, 2.34), (2.13, 2.89), (.94, 3.66),
                  (.62, 5.67), (1.23, 7.51), (2.23, 7.80), (2.23, 7.92), (0, 7.92)])
    m.ring(JADE, (0, 3.29, 0), 1.53, .34)
    # Loft a horizontal envelope in individually curved silk gores. Shared
    # endpoints keep the silhouette closed without a double-sided material.
    hull = [(0, -17), (2.47, -15.98), (4.48, -13.79), (6.54, -9.47),
            (7.72, -4.21), (7.95, .48), (7.32, 5.44), (5.82, 9.81),
            (4.01, 13.03), (1.96, 15.41), (0, 16.63)]
    per = m.quality(5, 2)
    def point(r, h, i):
        a = i*TAU/(12*per)
        radius = r*(.974+.026*math.sin(math.pi*(i % per)/per))
        return h, 20.72+radius*math.cos(a), radius*math.sin(a)
    for gores in range(12):
        rows = [[point(r, h, gores*per+i) for i in range(per, -1, -1)] for r, h in hull]
        m.surface(IVORY if gores % 2 else JADE, rows, wrap=False)
    for i in (2, 4, 6, 8):
        r, h = hull[i]
        m.ring(GOLD, (h, 20.72, 0), r*.99, .225, X, Y)
    m.disk(GOLD, (.48, 20.72, 7.81), 2.98, .88, .18, Z, m.quality(28, 12))
    m.disk(BLUE, (.48, 20.72, 8.22), 2.58, .29, .10, Z, m.quality(28, 12))
    m.star((.48, 20.72, 8.53), 2.27)
    for side in (-1, 1):
        m.disk(GOLD, (side*16.3, 20.72, 0), 1.88, .89, .21, X, m.quality(20, 10), Y)
        for sign in (-1, 1):
            m.rod(GOLD, (4.05*side, 10.76, 1.58*sign),
                  (4.80*side, 15.36, 4.53*sign), .122)
    # Elliptic vertical and horizontal stabilizers, each with a brass edge.
    for wing in (Y, Z):
        xaxis = unit(plus(mul(X, .88), mul(wing, -.48)))
        yaxis = cross(wing, xaxis)
        for key, length, thick in ((GOLD, 7.12, .44), (RED, 6.70, .63)):
            m.ellipsoid(key, (13.60, 20.72, 0), (3.53, thick, length), axis=yaxis,
                        across=xaxis, sides=m.quality(20, 10), rings=m.quality(6, 4))
    m.rod(GOLD, (16.41, 20.72, 0), (18.62, 20.72, 0), .45)
    for a in circle(3):
        blade = (0, math.sin(a+.47), math.cos(a+.47))
        hub = (18.30, 20.72, 0)
        m.ellipsoid(BLUE, plus(hub, mul(blade, 2.08)), (.36, 2.24, .61),
                    blade, X, sides=m.quality(10, 6), rings=m.quality(6, 4))
    m.ellipsoid(GOLD, (18.49, 20.72, 0), (.99, .77, .77))
    # A flattened oval section makes space for portholes on both sides.
    section = [(5.79*math.cos(a), 2.65*math.sin(a)) for a in circle(m.quality(32, 16))]
    m.turn(BLUE, [(0, 7.81), (.63, 7.81), (.88, 8.56), (1, 10.74),
                  (.94, 11.11), (0, 11.11)], section=section)
    m.turn(GOLD, [(0, 10.81), (1.01, 10.81), (1.05, 11.02), (.99, 11.36),
                  (0, 11.36)], section=section)
    for x in (-3.05, -1.04, 1.04, 3.05):
        for side in (-1, 1):
            normal = unit((x*.10, -.11, side))
            p = (x, 9.77, side*(2.05 if abs(x)>2 else 2.44))
            m.disk(GOLD, p, .73, .38, .10, normal, m.quality(14, 8))
            m.disk(IVORY, plus(p, mul(normal, .20)), .50, .14, .04,
                   normal, m.quality(12, 6))


ITEMS = [
    ("regatta-cup", "Кубок регати", "award", cup),
    ("harbour-beacon", "Вежа маяка", "award", beacon),
    ("pearl-orrery", "Світильник «Орбіта»", "decor", orrery),
    ("cloud-clipper", "Дирижабль «Хмарна варта»", "award", airship),
]


def bounds(points):
    axes = list(zip(*points))
    return {"min": list(map(min, axes)), "max": list(map(max, axes))}


def encode(model, metadata):
    binary = bytearray()
    views, accessors, primitives = [], [], []
    doc = {"asset": {"version": "2.0", "generator": "Orysa Atelier " + VERSION,
                     "extras": metadata},
           "scene": 0, "scenes": [{"nodes": [0]}],
           "nodes": [{"name": metadata["id"], "mesh": 0}],
           "meshes": [{"name": metadata["nameUk"], "primitives": primitives}],
           "materials": [material(key) for key in model.parts],
           "accessors": accessors, "bufferViews": views}

    def store(values, indices=False, position=False):
        binary.extend(bytes(-len(binary) % 4))
        offset = len(binary)
        if indices:
            binary.extend(struct.pack(f"<{len(values)}H", *values))
        else:
            for v in values:
                binary.extend(struct.pack("<3f", *v))
        views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(binary)-offset,
                      "target": 34963 if indices else 34962})
        acc = {"bufferView": len(views)-1, "componentType": 5123 if indices else 5126,
               "count": len(values), "type": "SCALAR" if indices else "VEC3"}
        if position:
            acc.update(bounds(values))
        accessors.append(acc)
        return len(accessors)-1

    for i, batch in enumerate(model.parts.values()):
        primitives.append({"material": i, "indices": store(batch.indices, indices=True),
                           "attributes": {"POSITION": store(batch.positions, position=True),
                                          "NORMAL": store(batch.normals)}})
    doc["buffers"] = [{"byteLength": len(binary)}]
    data = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf8")
    data += b" " * (-len(data) % 4)
    return (struct.pack("<4sII", b"glTF", 2, 28+len(data)+len(binary)) +
            struct.pack("<I4s", len(data), b"JSON") + data +
            struct.pack("<I4s", len(binary), b"BIN\0") + binary)


def build(output):
    output.mkdir(parents=True, exist_ok=True)
    collection = {"version": VERSION, "assets": []}
    for slug, title, category, shape in ITEMS:
        info = {"id": slug, "nameUk": title, "category": category, "creator": "Orysa",
                "license": None, "version": VERSION, "units": "m", "upAxis": "Y"}
        asset = {**info, "lods": []}
        for lod in (0, 1):
            model = Model(lod)
            shape(model)
            extent = bounds(p for batch in model.parts.values() for p in batch.positions)
            meta = {**info, "lod": lod, "bounds": extent}
            source = encode(model, meta)
            filename = f"{slug}.lod{lod}.glb"
            (output / filename).write_bytes(source)
            asset["lods"].append({
                "file": filename, "level": lod, "bytes": len(source), "bounds": extent,
                "vertices": sum(len(batch.positions) for batch in model.parts.values()),
                "triangles": sum(len(batch.indices)//3 for batch in model.parts.values()),
                "materials": len(model.parts), "sha256": hashlib.sha256(source).hexdigest()})
        collection["assets"].append(asset)
    (output/"collection.json").write_text(
        json.dumps(collection, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    return collection


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, default=Path("assets3d/atelier"))
    for entry in build(cli.parse_args().output)["assets"]:
        for level in entry["lods"]:
            print(level["file"], level["triangles"], "triangles,", level["bytes"], "bytes")
