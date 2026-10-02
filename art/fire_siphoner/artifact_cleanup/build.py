"""Remove only the two detached armor fittings; protect all actions and weapon geometry."""
import bpy,bmesh,sys,json,hashlib,ast
import numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;ART=UNIT.parent;OUT=HERE/'r1';OUT.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/actions'),str(UNIT)]
import anim_cookbook as ac,gear_kit as gk,fs_look
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=Path(bpy.data.filepath);source_sha=sha(source)
expected=json.loads((UNIT/'cheer_candidate/r1/receipt.json').read_text())['candidate_sha256'];assert source_sha==expected
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];prop=bpy.data.objects['Sol_Hand_Siphon'];scene=bpy.context.scene
ac.play(rig,bpy.data.actions['FS_Relaxed_Idle_R1']);ac.play(prop,bpy.data.actions['FS_Relaxed_Idle_R1_Prop']);scene.frame_set(1)
obj=bpy.data.objects['FS_Fantasy_Scaled_Torso_Skirt']
inspection=json.loads((HERE/'inspection.json').read_text());row=next(x for x in inspection if x['object']==obj.name)
comps=[x for x in row['waist_components'] if abs(x['center'][0])>.24]
assert len(comps)==10 and sum(x['n'] for x in comps)==148
chosen={i for c in comps for i in c['evaluated_vertex_ids']}
vs,tris=gk.world_mesh(obj);assert len(vs)==len(obj.data.vertices)==row['vertices']
assert [(m.type) for m in obj.modifiers]==['ARMATURE']
left=[i for i in chosen if vs[i,0]<0];right=[i for i in chosen if vs[i,0]>0]
assert len(left)==len(right)==74
faces=[f.index for f in obj.data.polygons if all(i in chosen for i in f.vertices)]
assert faces and not any(any(i in chosen for i in f.vertices) and not all(i in chosen for i in f.vertices) for f in obj.data.polygons)
attributes=obj.data.attributes;origids=[v.value-1 for v in attributes['FS_Scaled_Source_Vertex'].data]
inventory=json.loads((UNIT/'carry_candidate/scaled_inventory.json').read_text())
donor_comps=next(x for x in inventory if x['name']=='Torso')['components'];origchosen={origids[i] for i in chosen}
ownership=[i for i,c in enumerate(donor_comps) if set(c['ids'])&origchosen]
print('SELECTION',len(chosen),'vertices',len(faces),'faces','DONOR COMPONENTS',ownership,flush=True)
selection={'object':obj.name,'left_vertices':left,'right_vertices':right,'removed_vertices':sorted(chosen),'removed_faces':faces,'donor_source_components':ownership,'original_donor_vertex_ids':sorted(origchosen),'evaluated_components':comps}
(OUT/'selection.json').write_text(json.dumps(selection,indent=2),encoding='utf-8')
# Labeled diagnostic: color only the selected surfaces, then reopen untouched source.
fs_look.metal_look();fs_look.review_render(scene,transparent=True);scene.cycles.samples=12
for n in ('Fire_Siphoner_Death_Siphon','Fire_Siphoner_Death_Arrow_Prop','Fire_Siphoner_Death_Blood','Ground'):
 if n in bpy.data.objects:bpy.data.objects[n].hide_render=True
mat=bpy.data.materials.new('DIAGNOSTIC_Stray_Fittings');mat.use_nodes=True
bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(1,.005,.005,1);bs.inputs['Roughness'].default_value=.5
obj.data.materials.append(mat)
for i in faces:obj.data.polygons[i].material_index=len(obj.data.materials)-1
cam=gk.three_quarter_camera(name='FS_Stray_Fitting_Selection');gk.aim_camera(cam,(0,-.1,1.02),(2.7,5,-.35),1.25);gk.render_png(cam,OUT/'selection.png',(740,560))
bpy.ops.wm.open_mainfile(filepath=str(source));obj=bpy.data.objects[selection['object']]
for name,domain in [('FS_Cleanup_Source_Vertex','POINT'),('FS_Cleanup_Source_Face','FACE')]:
 assert name not in obj.data.attributes;attr=obj.data.attributes.new(name,'INT',domain)
 for i,v in enumerate(attr.data):v.value=i+1
bm=bmesh.new();bm.from_mesh(obj.data);bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm,geom=[bm.verts[i] for i in sorted(chosen)],context='VERTS');bm.to_mesh(obj.data);bm.free();obj.data.update()
candidate=OUT/'fire_siphoner_clean_model_r1.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
r={'source':str(source),'source_sha256':source_sha,'candidate':str(candidate),'candidate_sha256':sha(candidate),'builder_sha256':sha(__file__),'inspection_sha256':sha(HERE/'inspection.json'),'changed_object':obj.name,'selection':selection,'scope':'Remove exactly two detached donor-armor fittings only (148 vertices). All siphon geometry, grips, model remainder, materials, rig, and all actions protected.','status':'Cosmetic cleanup review pending; accepted animations unchanged. No sprite export or installation.'}
(OUT/'receipt.json').write_text(json.dumps(r,indent=2),encoding='utf-8');assert sha(source)==source_sha
print('CLEANUP SAVED',candidate,flush=True)
