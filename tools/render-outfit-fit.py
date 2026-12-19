import bpy, sys, math
from mathutils import Vector, Matrix
from pathlib import Path
root=Path(sys.argv[sys.argv.index('--')+1])
def render(sex):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    for name in ['body-'+sex,'top-tshirt','top-orysa-meridian','bottoms-orysa-axis','shoes','hair-short']:
        source=root/('static/models' if 'orysa-' in name else 'preview-models')/(name+'.glb')
        prev=set(scene.objects)
        bpy.ops.import_scene.gltf(filepath=str(source))
        new=set(scene.objects)-prev
        for o in new:
            if o.type=='MESH' and o.data.shape_keys and not name.startswith('body-'):
                sk=o.data.shape_keys.key_blocks
                if 'gender_female' in sk:sk['gender_female'].value=.92 if sex=='female' else 0
                if 'gender_male' in sk:sk['gender_male'].value=.88 if sex=='male' else 0
            if o.type=='MESH' and not any(m.type=='ARMATURE' for m in o.modifiers):o.hide_render=True
        for arm in [o for o in new if o.type=='ARMATURE']:
            for n in ['upperarm_l','upperarm_r']:
                b=arm.pose.bones.get(n)
                if not b:continue
                wm=arm.matrix_world
                pos=wm@b.head
                r=Matrix.Rotation((1 if pos.x>0 else -1)*(.55 if sex=='female' else .78),4,'Y')
                b.matrix=wm.inverted()@Matrix.Translation(pos)@r@Matrix.Translation(-pos)@wm@b.matrix
                bpy.context.view_layer.update()
    bpy.context.view_layer.update()
    # Validate evaluated vertices, rig/morph and the full dress render.
    meshes=[o for o in scene.objects if o.type=='MESH' and 'Cloth_orysa' in o.name]
    deps=bpy.context.evaluated_depsgraph_get()
    for o in meshes:
        ev=o.evaluated_get(deps); mesh=ev.to_mesh()
        assert all(math.isfinite(c) for v in mesh.vertices for c in v.co)
        print('EVALUATED',sex,o.name,len(mesh.vertices),[(k.name,k.value) for k in o.data.shape_keys.key_blocks],flush=True)
        ev.to_mesh_clear()
    center=Vector((0,0,.9));scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=32;scene.cycles.use_denoising=False;scene.render.resolution_x=640;scene.render.resolution_y=860
    def area(name,where,power,color,diameter):
        data=bpy.data.lights.new(name,'AREA');data.energy=power;data.color=color;data.shape='DISK';data.size=diameter
        o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=center+Vector(where);o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
    area('Key',(-2,-3,3),250,(1,.92,.82),3)
    area('Fill',(2,-2,1),160,(.78,.89,1),2.5)
    area('Rim',(.7,2,2.8),230,(1,.89,.75),2.1)
    w=bpy.data.worlds.new('Studio');scene.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs['Color'].default_value=(.16,.18,.21,1);w.node_tree.nodes['Background'].inputs['Strength'].default_value=.55
    data=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',data);scene.collection.objects.link(cam);cam.location=center+Vector((.5,-3.8,.15));cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();data.type='ORTHO';data.ortho_scale=2.0;scene.camera=cam
    scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast';scene.render.image_settings.file_format='PNG';scene.render.filepath=str(root/'renders'/('fit-'+sex+'.png'));bpy.ops.render.render(write_still=True)
for sex in ['male','female']:render(sex)
