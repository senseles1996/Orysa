"""Pack the web assets into a Blender collection and standalone model files.
blender -b -t 4 -P tools/runway/collection.py -- /path/to/output
"""
import sys
from math import pi
from pathlib import Path
import bpy

folder = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
folder.mkdir(exist_ok=True, parents=True)
src = Path(__file__).resolve().parents[2] / 'static' / 'models'
bpy.ops.wm.read_factory_settings(use_empty=True)
for i in (0, 1):
    bpy.ops.import_scene.gltf(filepath=str(src / f'runway-{i}.glb'))
scene = bpy.context.scene
objects = sorted((obj for obj in scene.objects if obj.type == 'MESH'), key=lambda obj: obj.name)
assert len(objects) == 6

for i, obj in enumerate(objects):
    if i in (0, 2):
        name = 'Mila' if i == 0 else 'Leo'
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        obj.name = name
        obj.data.name = name
        for face in obj.data.polygons:
            face.use_smooth = True
        obj.scale *= 1.78 if i == 0 else 1.87
        bpy.ops.export_scene.gltf(filepath=str(folder/f'Orysa-{name}.glb'),
                                  use_selection=True, export_image_format='AUTO')
        obj.scale = (1, 1, 1)
    obj.location.x = (i-2.5)*.39
    for mat in obj.data.materials:
        tree = mat.node_tree
        image = next(n for n in tree.nodes if n.type == 'TEX_IMAGE')
        emit = tree.nodes.get('Emission') or tree.nodes.new("ShaderNodeEmission")
        tree.links.new(image.outputs[0], emit.inputs[0])
        tree.links.new(emit.outputs[0], tree.nodes['Material Output'].inputs[0])

scene.world = bpy.data.worlds.new('Studio')
scene.world.color = (.42, .44, .48)
bpy.ops.object.camera_add(location=(0,-3,.5), rotation=(pi/2,0,0))
scene.camera = bpy.context.object
scene.camera.data.type = 'ORTHO'
scene.camera.data.ortho_scale = 2.51
scene.render.resolution_x = 2240
scene.render.resolution_y = 1080
scene.render.engine = 'CYCLES'
scene.cycles.samples = 4
scene.cycles.use_denoising = False
scene.view_settings.view_transform = 'Standard'
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        view = area.spaces.active
        view.region_3d.view_perspective = 'CAMERA'
        view.overlay.show_overlays = False
        view.shading.light = 'FLAT'
        view.shading.color_type = 'TEXTURE'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Orysa-Fashion.blend'), compress=True)
