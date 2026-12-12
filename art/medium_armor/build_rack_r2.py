"""Rack R2: restore original Nordwar lamellar skirt and test sharper sampling.

Only rack storage appearance changes. Approved carried R3 remains immutable.
"""
from pathlib import Path
import bpy,bmesh,json,hashlib,math,struct
from mathutils import Vector

HERE=Path(__file__).resolve().parent
BASE=HERE/'local_blends/medium_rack_r1.blend'
DONOR=HERE.parent/'varangian/gear/_source/prepared/varangian_armour.blend'
OUT=HERE/'review/rack_r2';OUT.mkdir(parents=True,exist_ok=True)
hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [BASE,DONOR,HERE/'local_blends/medium_carry_r3.blend']}
assert hashes[str(DONOR)]=='cd989efeaa02505c8d46a3909f7a2f85dfe4257814af3900a295b18d99b92c96'
bpy.ops.wm.open_mainfile(filepath=str(BASE))
scene=bpy.context.scene;cam=scene.camera;root=bpy.data.objects['Medium_Armour_Carry_Root']
old=bpy.data.objects['Medium_Armour_Nordwar_Chest_Only']
parent=old.parent;material=old.data.materials[0]
scene.cycles.samples=128;scene.cycles.use_denoising=False
scene.render.resolution_percentage=100

def render(name,px=64,ortho=64/46):
    cam.data.ortho_scale=ortho;scene.render.resolution_x=scene.render.resolution_y=px
    scene.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)

# A matched chest-only render isolates the sampling change before adding length.
scene.cycles.pixel_filter_type='GAUSSIAN';scene.cycles.filter_width=.45
render('short_sharp_raw')
with bpy.data.libraries.load(str(DONOR),link=False) as (_,dst):dst.objects=['Varangian_Armour_Torso']
donor=dst.objects[0];scene.collection.objects.link(donor)
adj={v.index:set() for v in donor.data.vertices}
for e in donor.data.edges:
    a,b=e.vertices;adj[a].add(b);adj[b].add(a)
remaining=set(adj);comps=[]
while remaining:
    start=min(remaining);remaining.remove(start);stack=[start];seen={start}
    while stack:
        for v in adj[stack.pop()]:
            if v not in seen:seen.add(v);remaining.discard(v);stack.append(v)
    comps.append(seen)
assert len(comps)==40
parts=[]
for ids,name in [([0,1],'Medium_Rack_Full_Chest_And_Skirt'),([2],'Medium_Rack_Skirt_Inner')]:
    keep=set().union(*(comps[i] for i in ids))
    obj=bpy.data.objects.new(name,donor.data.copy());scene.collection.objects.link(obj)
    bm=bmesh.new();bm.from_mesh(obj.data);bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index not in keep],context='VERTS')
    bm.to_mesh(obj.data);bm.free();obj.data.update()
    obj.parent=parent;obj.location=old.location.copy()
    obj.data.materials.clear();obj.data.materials.append(material)
    parts.append(obj)
bpy.data.objects.remove(donor,do_unlink=True)
old.hide_render=True;old.hide_viewport=True
assert [len(o.data.vertices) for o in parts]==[899,166]

# Full garment comes from untrimmed source components, no artificial stretching.
render('long_narrow_raw')
scene.cycles.pixel_filter_type='GAUSSIAN';scene.cycles.filter_width=1.5
render('long_gaussian_raw')
render('long_3x_raw',192)
scene.cycles.filter_width=.45

# Framing the complete garment affects the detail camera only; sprite anchors stay.
target=Vector((0,0,-.14));saved_loc=cam.location.copy();saved_rot=cam.rotation_euler.copy()
cam.location=saved_loc+target
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
render('lamellar_skirt_detail',520,1.02)
cam.location=saved_loc;cam.rotation_euler=saved_rot
render('lamellar_rack_native',64)
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'local_blends/medium_rack_r2.blend'))

# Longer garment silhouette for the unchanged local platform shading recipe.
deps=bpy.context.evaluated_depsgraph_get();vertices=[];faces=[]
for obj in [o for o in scene.objects if o.type=='MESH' and not o.hide_render]:
    evaluated=obj.evaluated_get(deps);me=evaluated.to_mesh();start=len(vertices)
    for v in me.vertices:
        w=evaluated.matrix_world@v.co;h=w.z+1
        vertices.append((w.x+(3.3/5.8)*h,w.y+(2.6/5.8)*h,-1))
    faces.extend([tuple(start+i for i in p.vertices) for p in me.polygons])
    evaluated.to_mesh_clear();obj.hide_render=True
mesh=bpy.data.meshes.new('Longer rack skirt shadow');mesh.from_pydata(vertices,[],faces);mesh.update()
obj=bpy.data.objects.new(mesh.name,mesh);scene.collection.objects.link(obj)
m=bpy.data.materials.new('Rack shadow black R2');m.use_nodes=True
bsdf=m.node_tree.nodes.get('Principled BSDF');bsdf.inputs['Base Color'].default_value=(0,0,0,1);bsdf.inputs['Specular IOR Level'].default_value=0
mesh.materials.append(m);render('lamellar_rack_shadow',128,128/46)
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in hashes.items())
receipt={'status':'R2 rack correction, review pending','protected_source_hashes':hashes,
         'restored_source_components':[0,1,2],'new_parts':[{'name':o.name,'vertices':len(o.data.vertices),'faces':len(o.data.polygons)} for o in parts],
         'operation':'Replace waist-trimmed chest with original uncut front/back shells and original lower lining; retain matching shoulder caps',
         'source_hem_z_before_after':[.975,.6662198901176453],'added_original_length_m':.975-.6662198901176453,
         'protected':'Rack alignment/scale, R3 shader, shoulder meshes, carry model, workbench and native assets',
         'blur_cause':'R1 set scene.render.filter_size but Cycles uses scene.cycles.filter_width, which remained at default 1.5px',
         'render_test':'Direct native Cycles Gaussian 0.45px; original actual Cycles Gaussian 1.5px; 3x Gaussian 1.5px downsample comparison',
         'samples':128,'denoise':False,'rack_pixels_per_m':46,'direction_and_lights':'Same 45-degree upright root and native-v7 fixed lights as R1'}
(HERE/'rack_r2_render_receipt.json').write_text(json.dumps(receipt,indent=2))
print('R2 long skirt and sampling comparisons rendered.')
