import bpy, sys, math
from mathutils import Vector
from pathlib import Path
root=Path(sys.argv[sys.argv.index('--')+1])
def render(name, output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(root/'static/models'/f'{name}.glb'))
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith('Cloth_')]
    print(name,"meshes",[(o.name,len(o.data.vertices),len(o.data.polygons)) for o in meshes],flush=True)
    for o in bpy.context.scene.objects:
        if o.type=='MESH' and o not in meshes: o.hide_render=True
    points=[o.matrix_world @ Vector(v) for o in meshes for v in o.bound_box]
    low=Vector(min(v[i] for v in points) for i in range(3)); high=Vector(max(v[i] for v in points) for i in range(3));center=(low+high)/2;size=high-low
    print("bounds",low,high,flush=True)
    scene=bpy.context.scene
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=48;scene.cycles.use_denoising=False
    scene.render.resolution_x=640;scene.render.resolution_y=780;scene.render.resolution_percentage=100
    scene.render.film_transparent=True
    # Product photography with cool rim and neutral key. No decorative props.
    def area(name,where,power,color,diameter):
        data=bpy.data.lights.new(name,'AREA');data.energy=power;data.color=color;data.shape='DISK';data.size=diameter
        o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=center+Vector(where);o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
    area('Softbox key',(-2,-3,3),250,(1,.92,.82),3.0)
    area('Cool fill',(2,-2,1),160,(.78,.89,1),2.5)
    area('Rim',(.7,2,2.8),230,(1,.89,.75),2.1)
    world=bpy.data.worlds.new('Studio');scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs['Color'].default_value=(.22,.24,.28,1);world.node_tree.nodes['Background'].inputs['Strength'].default_value=.65
    data=bpy.data.cameras.new('Product camera');cam=bpy.data.objects.new('Product camera',data);scene.collection.objects.link(cam)
    cam.location=center+Vector((1.8,-2.5,.95) if name.startswith('shoes-') else (.65,-2.5,.25));cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    data.type='ORTHO';data.ortho_scale=max(size.x*1.26,size.z*1.17);scene.camera=cam
    scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA';scene.render.filepath=str(root/'renders'/output)
    bpy.ops.render.render(write_still=True)
items=sys.argv[sys.argv.index('--')+2:] or ['top-orysa-meridian','bottoms-orysa-axis']
for name in items:render(name,name.split('orysa-')[-1]+'.png')
