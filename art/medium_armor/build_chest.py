"""Review-only chest extraction from Nordwar's original prepared steel armor.

Headless Blender 4.4. Keeps source UVs/material, front and back shell only.
No worker sprites or installed files are changed. Source blend is immutable.
"""
from pathlib import Path
import bpy,bmesh,json,hashlib,math
from mathutils import Vector
HERE=Path(__file__).resolve().parent
SOURCE=HERE.parents[1]/'art/varangian/gear/_source/prepared/varangian_armour.blend'
OUT=HERE/'review';OUT.mkdir(exist_ok=True)
LOCAL=HERE/'local_blends';LOCAL.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(SOURCE),link=False) as (src,dst):
    dst.objects=['Varangian_Armour_Torso']
obj=dst.objects[0];bpy.context.scene.collection.objects.link(obj)
obj.name='Medium_Armour_Nordwar_Chest_Only'
adj={v.index:set() for v in obj.data.vertices}
for edge in obj.data.edges:
    a,b=edge.vertices;adj[a].add(b);adj[b].add(a)
remaining=set(adj);components=[]
while remaining:
    stack=[min(remaining)];remaining.remove(stack[0]);seen=set(stack)
    while stack:
        for v in adj[stack.pop()]:
            if v not in seen:seen.add(v);remaining.discard(v);stack.append(v)
    components.append(seen)
keep=components[0]|components[1]
bm=bmesh.new();bm.from_mesh(obj.data);bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index not in keep],context='VERTS')
# Remove the donor's long lower flaps at the waist. Interpolate original UVs.
bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
    dist=0.000001,plane_co=(0,0,.975),plane_no=(0,0,1),clear_inner=True)
bm.to_mesh(obj.data);bm.free();obj.data.update()
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=48
scene.cycles.use_denoising=True
scene.render.resolution_x=512;scene.render.resolution_y=512
scene.render.resolution_percentage=100;scene.render.film_transparent=True
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast'
world=bpy.data.worlds.new('Review World');scene.world=world;world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(.35,.36,.39,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=.6
target=Vector((0,.015,1.19))
def area(name,location,power,size):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size
    o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=location
    o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
area('Key',(-2.4,-3.2,4.2),230,2.4)
area('Fill',(2.6,-2.4,2.5),110,2.5)
area('Rim',(.7,2.5,3.1),90,2)
cd=bpy.data.cameras.new('Review Camera');cam=bpy.data.objects.new('Review Camera',cd)
scene.collection.objects.link(cam);scene.camera=cam;cd.type='ORTHO';cd.ortho_scale=.61
def camera(az,elev):
    a,e=math.radians(az),math.radians(elev)
    cam.location=target+Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))*4
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
for name,az,elev in [('front',0,12),('three_quarter',25,24),('back',180,12)]:
    camera(az,elev);scene.render.filepath=str(OUT/f'chest_{name}.png')
    bpy.ops.render.render(write_still=True)
camera(25,24)
bpy.ops.wm.save_as_mainfile(filepath=str(LOCAL/'medium_chest_r1.blend'))
receipt={'source':str(SOURCE),'sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
 'object':'Varangian_Armour_Torso','retained_components':[0,1],'waist_cut_z':.975,
 'removed':'All other components: limbs, shoulders, collar, belts, buckles and straps; shell below waist',
 'material_policy':'Original steel material, images and UVs; no recolor',
 'vertices':len(obj.data.vertices),'faces':len(obj.data.polygons),
 'source_component_count':len(components),'status':'Review candidate; not approved or installed',
 'image_nodes':[{'name':n.image.name,'packed':bool(n.image.packed_file),'path':n.image.filepath}
    for m in obj.data.materials if m and m.use_nodes for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]}
(HERE/'chest_receipt.json').write_text(json.dumps(receipt,indent=2))
print('Chest review saved:',OUT,flush=True)
