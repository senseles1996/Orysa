"""Blender 4.3: blender -b -t 4 -P tools/runway/build.py
Build closed lofts with separate leg volumes, projected front/back UVs,
and orthographic posters for the low-power path and distant figures.
"""
import bpy
import numpy as np
from math import pi, sin, cos, exp
from pathlib import Path

src = Path(__file__).resolve().parent
import sys
sys.path.insert(0, str(src))
from fashion import fashion
out = src.parents[1] / 'static'
# front centre, back centre, hairline envelope to sole, split at crotch
models = [
    (126, 897, 29, 990, 577), (377, 1150, 39, 990, 565),
    (633, 1408, 25, 990, 579), (129, 897, 74, 960, 594),
    (372, 1151, 74, 960, 914), (618, 1403, 79, 960, 550)
]


def boundaries(y, index, back):
    if index < 3:
        edges = ([768, 1025, 1285, 1536] if back else
                 [0, 248 if y < 410 else 255, 505, 768])
    elif back:
        edges = [758, 1032, 1269, 1536]
    else:
        edges = [0, 262 if y < 450 else 255, 481 if y < 470 else 490, 758]
    i = index % 3
    return edges[i:i+2]


def build(i, mask, mat):
    cx, bx, top, end, fork = models[i]
    height = end - top
    vertices, faces, uvs = [], [], []
    def extent(y, leg, back):
        a, b = boundaries(y, i, back)
        center = bx if back else cx
        if leg:
            if (leg < 0) != back:
                b = center
            else:
                a = center
        ink = np.where(mask[y, a:b])[0] + a
        if len(ink):
            # Ignore adjacent garments caught by a column at a cuff.
            chunks = np.split(ink, np.where(np.diff(ink)>6)[0]+1)
            ink = np.concatenate([c for c in chunks if len(c) >= len(max(chunks,key=len))*.2])
        if len(ink) < 5:
            return extent(y + (1 if y < fork else -1), leg, back)
        return ink[0]+1., ink[-1]-1.

    # Paired half-rings share positions at their side seams but have distinct UVs.
    def loft(start, stop, leg):
        n = 16
        rings = []
        rows = list(range(start, stop, 5))
        if not leg:
            rows = list(range(start, start+140, 2)) + rows[28:]
        for y in rows + [stop]:
            t = (y-top)/height
            left, right = extent(y, leg, False)
            rear_l, rear_r = extent(y, leg, True)
            radius = (right-left)*.5
            mid = (right+left)*.5
            if leg:
                shoe = max(0, min(1, (t-.931)*22))
                depth = min(68, radius*1.18) + shoe*37
                offset = shoe*38
            else:
                depth = np.interp(t, [0,.033,.084,.127,.145,.21,.33,.49,.57,.9],
                                  [17,53,50,34,40,68,77,73,67,82])
                offset = np.interp(t,[0,.09,.14,.26,.42,.54],[0,9,6,-1,1,0])
            ring = []
            for j in range(2*n):
                theta = pi*j/n
                x, z = -cos(theta), sin(theta)
                d = z*depth
                if not leg:
                    # Nose, jaw and brow; give the hood extra volume behind the neck.
                    if z > 0 and t < .13:
                        d += exp(-(x/.19)**2-((t-.066)/.013)**2)*10
                        d += exp(-(x/.5)**2-((t-.091)/.016)**2)*4
                    if i in (1,5) and z < 0:
                        d -= 23*exp(-((t-.16)/.05)**2)*(-z)
                    if .17 < t < .54:
                        ease = min(1,(t-.17)*20,(.54-t)*30)
                        d -= z*18*exp(-((abs(x)-.66)/.1)**2)*ease
                width = np.interp(t,[0,.14,.22,.53,.95,1],[1,1,1.13,1.10,1.08,1.05])
                vertices.append((width*(mid+x*radius-cx)/height, -(offset+d)/height, 1-t))
                ring.append(len(vertices)-1)
            # Keep side seams inside the texture. White gutters are not
            # surface colour, especially between curls and behind the ears.
            coords = []
            for j in range(n*2+1):
                f = (1-cos(pi*j/n))*.5
                lo, hi = (left, right) if j <= n else (rear_l, rear_r)
                margin = min(10 if t < .049 else 4 if t < .16 else 6, (hi-lo)*.15)
                f += (1-2*f)**3 * margin / (hi-lo)
                u = lo+f*(hi-lo) if j <= n else hi-f*(hi-lo)
                coords.append((u/1536, 1-max(top+4, min(y,end-3))/1024))
            if rings:
                prev, pc = rings[-1]
                for j in range(n*2):
                    k = (j+1)%(n*2)
                    faces.append((prev[j],ring[j],ring[k],prev[k]))
                    uvs.extend([pc[j],coords[j],coords[j+1],pc[j+1]])
            rings.append((ring,coords))
        for ring,coords in [rings[0],rings[-1]]:
            faces.append(ring if ring is rings[0][0] else ring[::-1])
            uvs.extend([coords[n//2]]*len(ring))

    loft(top,fork,0)
    for leg in (-1,1):
        loft(fork-5,end,leg)
    mesh = bpy.data.meshes.new(f'Look{i+1}')
    mesh.from_pydata(vertices, [], faces)
    uv = mesh.uv_layers.new()
    uv.data.foreach_set('uv',np.array(uvs,dtype=np.float32).ravel())
    mesh.materials.append(mat)
    for poly in mesh.polygons:
        poly.use_smooth = True
    ob = bpy.data.objects.new(mesh.name,mesh)
    bpy.context.collection.objects.link(ob)
    return ob


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 4
scene.cycles.use_denoising = False
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'WEBP'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.image_settings.quality = 94
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x, scene.render.resolution_y = 336, 1008
bpy.ops.object.camera_add(location=(0,-3,.5), rotation=(pi/2,0,0))
scene.camera = bpy.context.object
scene.camera.data.type = 'ORTHO'
scene.camera.data.ortho_scale = 1
for sheet, name in enumerate(['1f08','c45f','sofia']):
    if '--sofia' in sys.argv and sheet != 2:
        continue
    if sheet != 2:
        image = bpy.data.images.load(str(src/(name+'.jpg')))
        pixels = np.empty(len(image.pixels),np.float32)
        image.pixels.foreach_get(pixels)
        mask = pixels.reshape(1024,1536,4)[::-1,:,:3].min(axis=2) < .74
    mat = bpy.data.materials.new('Studio'+str(sheet))
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes,mat.node_tree.links
    tex = nodes.new('ShaderNodeTexImage')
    if sheet != 2:
        tex.image = image
    emission = nodes.new('ShaderNodeEmission')
    links.new(tex.outputs[0],emission.inputs[0])
    links.new(emission.outputs[0], nodes['Material Output'].inputs[0])
    group = []
    for index in range(sheet*3,min(7,sheet*3+3)):
        ob = fashion(index) if index in (0,2,6) else build(index,mask,mat)
        group.append(ob)
        scene.render.filepath = str(out/f'runway-{index+1}.webp')
        bpy.ops.render.render(write_still=True)
        ob.hide_render = True
    for ob in group:
        tree=ob.data.materials[0].node_tree
        pic=next(n for n in tree.nodes if n.type=='TEX_IMAGE')
        tree.links.new(pic.outputs[0],tree.nodes['Principled BSDF'].inputs['Base Color'])
        tree.links.new(tree.nodes['Principled BSDF'].outputs[0],tree.nodes['Material Output'].inputs[0])
    bpy.ops.object.select_all(action='DESELECT')
    for ob in group:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(out/'models'/f'runway-{sheet}.glb'),
                              use_selection=True,export_image_format='JPEG' if sheet!=1 else 'AUTO',export_jpeg_quality=94,
                              export_normals=False,export_yup=True)
