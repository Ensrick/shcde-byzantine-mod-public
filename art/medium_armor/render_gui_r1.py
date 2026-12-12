"""Medium armor GUI: approved garment, icon camera, original mesh/materials."""
from pathlib import Path
import bpy,math,json,hashlib
from mathutils import Vector

HERE=Path(__file__).resolve().parent
SOURCE=HERE/'local_blends/medium_rack_r2.blend'
OUT=HERE/'review/gui_r1';OUT.mkdir(parents=True,exist_ok=True)
source_hash=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene;root=bpy.data.objects['Medium_Armour_Carry_Root']
visible=[o for o in scene.objects if o.type=='MESH' and not o.hide_render]
assert len(visible)==4 and sum(len(o.data.vertices) for o in visible)==1432
scene.render.engine='CYCLES';scene.cycles.samples=128;scene.cycles.use_denoising=False
scene.cycles.pixel_filter_type='GAUSSIAN';scene.cycles.filter_width=.45
scene.render.resolution_x=scene.render.resolution_y=400;scene.render.resolution_percentage=100
scene.render.film_transparent=True;scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
target=Vector((0,0,-.18));cam=scene.camera
cam.location=target+Vector((0,-4,1.05))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO';cam.data.ortho_scale=.91
# UI studio lighting affects the icon presentation only; armor shaders are
# the approved R3/R2 nodes, unchanged. Native UI icons provide the benchmark.
for o in list(scene.objects):
    if o.type=='LIGHT':bpy.data.objects.remove(o,do_unlink=True)
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.35,.37,.42,1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.55
def light(name,position,power,size,color):
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;data.color=color
    obj=bpy.data.objects.new(name,data);scene.collection.objects.link(obj);obj.location=position
    obj.rotation_euler=(target-obj.location).to_track_quat('-Z','Y').to_euler()
light('GUI key',(-2.4,-3.2,4.0),400,2.4,(1,.94,.86))
light('GUI fill',(2.6,-2.4,2.3),220,2.5,(.9,.95,1))
light('GUI rim',(.7,2.5,3.0),200,2.0,(1,.94,.87))
for label,angle in [('front',0),('quarter',18)]:
    root.rotation_euler=(0,0,math.radians(angle));bpy.context.view_layer.update()
    scene.render.filepath=str(OUT/f'{label}_raw.png');bpy.ops.render.render(write_still=True)
root.rotation_euler=(0,0,math.radians(18));bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'local_blends/medium_gui_r1.blend'))
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==source_hash
(HERE/'gui_r1_render_receipt.json').write_text(json.dumps({'source':str(SOURCE),'source_sha256_unchanged':source_hash,
    'source_approval':'R2 garment appearance and R4 rack accepted before GUI work',
    'visible_objects':[o.name for o in visible],'visible_vertices':sum(len(o.data.vertices) for o in visible),
    'mesh_material_changes':False,'presentation':'Frontal and 18-degree GUI view, 14.7-degree elevation, soft studio lights',
    'samples':128,'cycles_filter':.45,'author_review':'pending','installed':False},indent=2))
print('GUI R1 icon renders ready; approved source unchanged.')
