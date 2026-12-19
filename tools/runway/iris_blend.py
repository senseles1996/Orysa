"""Build and check a self-contained Iris scene.
blender -b -t 4 -P tools/runway/iris_blend.py -- /path/to/Orysa-Model.glb
"""
from pathlib import Path
from math import pi
import sys
import bpy
from mathutils import Vector

path = Path(sys.argv[sys.argv.index('--')+1]).resolve()
folder = path.parent
src = Path(__file__).resolve().parents[2] / 'static'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(path))
scene = bpy.context.scene
actor, = (obj for obj in scene.objects if obj.type == 'MESH' and obj.find_armature())
arm = actor.find_armature()
assert arm is not None and len(arm.pose.bones)==60
animation = arm.animation_data
clips = {strip.action.name.split('_')[0]:strip.action for track in animation.nla_tracks
         for strip in track.strips}
assert set(clips)=={'Idle8','Stride8','Wave8'}, list(clips)
for key, clip in clips.items():
    animation.action=clip
    def pose(frame):
        scene.frame_set(frame)
        return [b.tail.copy() for b in arm.pose.bones]
    a=pose(0)
    delta=max((p-q).length for t in (5,15,25,32) for p,q in zip(a,pose(t)))
    assert delta>.001
    print('Checked motion',key,round(delta,4))
animation.action=clips['Wave8']
scene.frame_start=0
scene.frame_end=int(clips['Wave8'].frame_range[1])-1
scene.frame_set(0)
assert 1.5<actor.dimensions.z<1.95, actor.dimensions
for face in actor.data.polygons:
    face.use_smooth=True
for material in actor.data.materials:
    nodes=material.node_tree.nodes
    tex=next(n for n in nodes if n.type=='TEX_IMAGE')
    bsdf=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    bsdf.inputs['Roughness'].default_value=.74
    bsdf.inputs['Specular IOR Level'].default_value=.19
    material.node_tree.links.new(tex.outputs[0],bsdf.inputs['Base Color'])

scene.render.engine='CYCLES'
scene.cycles.samples=40
scene.cycles.use_denoising=False
scene.cycles.max_bounces=2
scene.render.resolution_x=1080
scene.render.resolution_y=1440
scene.view_settings.view_transform='Standard'
scene.world=bpy.data.worlds.new('Soft ambient')
scene.world.color=(.43,.42,.49)
def face_at(obj,point):
    obj.rotation_euler=(Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()
def light(name,pos,energy,radius,color):
    bpy.ops.object.light_add(type='AREA',location=pos)
    obj=bpy.context.object
    obj.name=name
    obj.data.energy=energy
    obj.data.shape='DISK'
    obj.data.size=radius
    obj.data.color=color
    face_at(obj,(0,0,1.2))
light('Window',(-1.7,-2.1,2.8),78,2.1,(1,.88,.74))
light('Bounce',(1.8,-1.6,1.8),42,2,(.75,.83,1))
light('Sunset',(-1.35,1.9,2.2),186,1.1,(1,.52,.29))
bpy.ops.object.camera_add(location=(0,-4.9,.9))
cam=bpy.context.object
cam.rotation_euler=(pi/2,0,0)
cam.data.lens=90
cam.data.sensor_fit='VERTICAL'
cam.data.sensor_height=36
scene.camera=cam
bpy.ops.mesh.primitive_plane_add(size=2,location=(0,2.4,.9),rotation=(pi/2,0,0))
bg=bpy.context.object
bg.name='Dusk | photographic background'
bg.scale=(2.72,1.53,1)
bg.visible_shadow=False
m=bpy.data.materials.new('Panorama')
m.use_nodes=True
tree=m.node_tree
node=tree.nodes.new('ShaderNodeTexImage')
node.image=bpy.data.images.load(str(src/'studio-horizon.webp'))
emit=tree.nodes.new('ShaderNodeEmission')
tree.links.new(node.outputs['Color'],emit.inputs['Color'])
tree.links.new(emit.outputs[0],tree.nodes['Material Output'].inputs['Surface'])
bg.data.materials.append(m)
# Camera projection carries the backdrop down onto a continuous floor.
# Contact occlusion follows the feet when the character moves.
bg.visible_diffuse=False
bg.visible_glossy=False
bpy.ops.mesh.primitive_plane_add(size=4,location=(0,0,.003))
floor=bpy.context.object
floor.name='Contact shadow'
mat=m.copy()
mat.name='Ground | projected panorama'
floor.data.materials.append(mat)
tree=mat.node_tree
def connect(src,output,dest,input):
    tree.links.new(src.outputs[output],dest.inputs[input])
coord=tree.nodes.new('ShaderNodeTexCoord')
uv=tree.nodes.new('ShaderNodeMapping')
scale_y=(4.9+2.4)*.4/3.06
scale_x=scale_y*.75*9/16
uv.inputs['Scale'].default_value=(scale_x,scale_y,1)
uv.inputs['Location'].default_value=(.5-scale_x*.5,.5-scale_y*.5,0)
sampler=next(n for n in tree.nodes if n.type=='TEX_IMAGE')
ao=tree.nodes.new('ShaderNodeAmbientOcclusion')
ao.inputs['Distance'].default_value=.31
ao.samples=8
connect(coord,'Window',uv,'Vector')
connect(uv,'Vector',sampler,'Vector')
connect(sampler,'Color',ao,'Color')
connect(ao,'Color',next(n for n in tree.nodes if n.type=='EMISSION'),'Color')
bpy.data.texts.load(str(src/'scans-LICENSE.txt'))
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        view=area.spaces.active
        view.region_3d.view_perspective='CAMERA'
        view.overlay.show_overlays=False
        view.shading.light='FLAT'
        view.shading.color_type='TEXTURE'
bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True)
bpy.context.view_layer.objects.active=arm
bpy.context.preferences.filepaths.save_version=0
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Orysa-Iris.blend'),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(folder/'Orysa-Iris.blend'))
scene=bpy.context.scene
assert len([o for o in scene.objects if o.type=='ARMATURE' and len(o.pose.bones)==60])==1
assert all(image.packed_file for image in bpy.data.images if image.source=='FILE')
scene.render.resolution_percentage=45
scene.render.filepath=str(folder/'frame.png')
scene.frame_set(32)
bpy.ops.render.render(write_still=True)
print('IRIS VALIDATED')
