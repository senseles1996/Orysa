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
for i in (0, 1, 2):
    bpy.ops.import_scene.gltf(filepath=str(src / f'runway-{i}.glb'))
scene = bpy.context.scene
objects = sorted((obj for obj in scene.objects if obj.type == 'MESH' and obj.find_armature()), key=lambda obj: obj.name)
assert len(objects) == 7

for i, obj in enumerate(objects):
    rig = obj.find_armature()
    assert rig is not None
    root = rig
    while root.parent:
        root = root.parent
    if i in (0, 2, 6):
        name = {0:'Mila', 2:'Leo', 6:'Sofia'}[i]
        bpy.ops.object.select_all(action='DESELECT')
        for part in (root, *root.children_recursive):
            part.select_set(True)
        bpy.context.view_layer.objects.active = obj
        obj.name = name
        obj.data.name = name
        for face in obj.data.polygons:
            face.use_smooth = True
        root.scale *= 1.87 if i == 2 else 1.78
        bpy.ops.export_scene.gltf(filepath=str(folder/f'Orysa-{name}.glb'),
                                  use_selection=True, export_anim_single_armature=False,
                                  export_image_format='AUTO')
        root.scale = (1, 1, 1)
    # glTF imports the first clip of each sheet as the sole active action.
    # Start the collection with all seven characters breathing together.
    tracks = rig.animation_data.nla_tracks
    idle = next(strip.action for track in tracks for strip in track.strips
                if strip.action.name.startswith(f'Idle{i+1}_'))
    rig.animation_data.action = idle
    root.location.x = (i-3)*.39
    for mat in obj.data.materials:
        tree = mat.node_tree
        image = next(n for n in tree.nodes if n.type == 'TEX_IMAGE')
        emit = tree.nodes.get('Emission') or tree.nodes.new("ShaderNodeEmission")
        tree.links.new(image.outputs[0], emit.inputs[0])
        tree.links.new(emit.outputs[0], tree.nodes['Material Output'].inputs[0])

scene.frame_end = 12*scene.render.fps
scene.world = bpy.data.worlds.new('Studio')
scene.world.color = (.42, .44, .48)
bpy.ops.object.camera_add(location=(0,-3,.5), rotation=(pi/2,0,0))
scene.camera = bpy.context.object
scene.camera.data.type = 'ORTHO'
scene.camera.data.ortho_scale = 2.86
scene.render.resolution_x = 2700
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
