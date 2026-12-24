"""Blender 4.3.2. Select the expression channels used by the Orysa animations."""
import bpy, os, sys
idx=int(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=os.path.abspath('base/model%d/model.fbx'%idx),use_anim=False,use_image_search=False,ignore_leaf_bones=False)
for o in list(bpy.context.scene.objects):
 if o.name.endswith('Cornea'):bpy.data.objects.remove(o,do_unlink=True);continue
 if o.type=='MESH':
  if o.data.shape_keys:
   for k in list(o.data.shape_keys.key_blocks):
    if k.name=='Basis':continue
    if k.name not in set('browDownLeft browDownRight browInnerUp browOuterUpLeft browOuterUpRight cheekSquintLeft cheekSquintRight eyeBlinkLeft eyeBlinkRight eyeLookDownLeft eyeLookDownRight eyeLookInLeft eyeLookInRight eyeLookOutLeft eyeLookOutRight eyeLookUpLeft eyeLookUpRight eyeSquintLeft eyeSquintRight eyeWideLeft eyeWideRight jawOpen mouthClose mouthDimpleLeft mouthDimpleRight mouthSmileLeft mouthSmileRight mouthUpperUpLeft mouthUpperUpRight noseSneerLeft noseSneerRight'.split()):
     o.shape_key_remove(k)
bpy.ops.export_scene.gltf(filepath=os.path.realpath('mp%d-raw.glb'%idx),export_format='GLB',export_materials='PLACEHOLDER',export_morph=True,export_morph_normal=False,export_yup=True,export_animations=False,export_texcoords=True,export_normals=True,export_tangents=False,export_skins=True,export_apply=False)
