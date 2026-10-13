"""Approved lamellar meshes/shaders on the protected R101 actor; no pose edit."""
from pathlib import Path
import sys,json,bpy,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r100'));import cuff_layers as c
I=json.loads((H/'intake.json').read_text(encoding='utf-8'));A=I['approved_appearance'];S=I['current']
names=[row['object'] for row in I['lamellar']];horse=['Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Cataphract_R8_Fitted_Throat_Neck_Armor','Cataphract_R9_Joined_Poll_Face_Armor','Cataphract_R13_Upper_Tail_Lamellar_Closure']
assert c.a.g.sha(A['scene'])==A['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=A['scene']);c.a.frame(1)
donor={};material_names=[]
for name in names:
 ob=bpy.data.objects[name];old=next(m for m in ob.modifiers if m.type=='ARMATURE').object
 donor[name]={'geometry':c.a.g.geo(ob),'bind_relative':[list(row) for row in old.matrix_world.inverted()@ob.matrix_world],'rest':{b.name:[list(row) for row in b.matrix_local] for b in old.data.bones},'materials':[c.a.g.material(s.material) for s in ob.material_slots]}
for name in horse:material_names.extend(s.material.name for s in bpy.data.objects[name].material_slots)
material_names=list(dict.fromkeys(material_names));materials={n:c.a.g.material(bpy.data.materials[n]) for n in material_names};horse_bindings={n:bpy.data.objects[n].material_slots[0].material.name for n in horse}
assert c.a.g.sha(S['scene'])==S['sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);c.a.frame(1);protected=c.a.snapshot();target=bpy.data.objects[c.a.ACTOR]
phases=[]
for phase in [1,19,37,55,73,91,109,127,145]:
 c.a.frame(phase);phases.append({'frame':phase,'pose':{n:np.array([b.matrix for b in bpy.data.objects[n].pose.bones]) for n in [c.a.ACTOR,c.a.HORSE]},'gear':{n:np.array(bpy.data.objects[n].matrix_world) for n in [c.a.SWORD,c.a.SHIELD]},'hand':c.a.surface(bpy.data.objects[c.common.HAND])})
c.a.frame(1);original_objects=set(bpy.data.objects)
with bpy.data.libraries.load(A['scene'],link=False) as (src,dst):dst.objects=list(names);dst.materials=list(material_names)
rows=[];keep=set(dst.objects);matmap=dict(zip(material_names,dst.materials))
for source_name,ob in zip(names,dst.objects):
 assert ob is not None and c.a.g.geo(ob)==donor[source_name]['geometry'];assert [c.a.g.material(s.material) for s in ob.material_slots]==donor[source_name]['materials']
 weighted={ob.vertex_groups[w.group].name for v in ob.data.vertices for w in v.groups if ob.vertex_groups[w.group].name in donor[source_name]['rest'] and ob.vertex_groups[w.group].name in target.data.bones and target.data.bones[ob.vertex_groups[w.group].name].use_deform}
 assert weighted;error=max(c.a.err(target.data.bones[n].matrix_local,donor[source_name]['rest'][n]) for n in weighted);assert error<2e-6
 bpy.context.scene.collection.objects.link(ob);ob.name='Mameluke_R102_Lamellar_'+source_name;ob.parent=target;ob.parent_type='OBJECT';ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix(donor[source_name]['bind_relative'])
 for mod in ob.modifiers:
  if mod.type=='ARMATURE':mod.object=target
 ob.hide_render=False;ob.hide_viewport=False;ob.hide_set(False)
 rows.append({'object':ob.name,'source_object':source_name,'original_donor_geometry_sha':donor[source_name]['geometry'],'weighted_rest_error':error,'materials':[s.material.name for s in ob.material_slots]})
# Delete only newly imported unused dependency objects; original scene data stays.
for ob in list(bpy.data.objects):
 if ob not in original_objects and ob not in keep:bpy.data.objects.remove(ob,do_unlink=True)
for name in c.ARMOR:bpy.data.objects[name].hide_render=True
changed=[]
for name,source_mat in horse_bindings.items():
 mat=matmap[source_mat];assert c.a.g.material(mat)==materials[source_mat];ob=bpy.data.objects[name];assert len(ob.material_slots)==1;ob.material_slots[0].link='OBJECT';ob.material_slots[0].material=mat;changed.append({'object':name,'source_material':source_mat,'material':mat.name})
under=bpy.data.objects['Mameluke_R56_Saddle_Rear_Coverage_Underlap'];under.material_slots[0].link='OBJECT';under.material_slots[0].material=matmap[horse_bindings[horse[0]]];changed.append({'object':under.name,'source_material':horse_bindings[horse[0]],'material':under.material_slots[0].material.name})
counts=c.a.verify_protected(protected)

def check(label):
 out=[]
 for expected in phases:
  c.a.frame(expected['frame']);pe=max(c.a.err(v,np.array([b.matrix for b in bpy.data.objects[n].pose.bones])) for n,v in expected['pose'].items());ge=max(c.a.err(v,bpy.data.objects[n].matrix_world) for n,v in expected['gear'].items());he=c.a.err(c.a.surface(bpy.data.objects[c.common.HAND]),expected['hand']);assert max(pe,ge,he)<2e-5
  out.append({'frame':expected['frame'],'pose_error':pe,'gear_error':ge,'original_hand_surface_error':he})
 for row in rows:
  ob=bpy.data.objects[row['object']];assert c.a.g.geo(ob)==row['original_donor_geometry_sha'];assert [c.a.g.material(s.material) for s in ob.material_slots]==donor[row['source_object']]['materials'];assert all(m.object==bpy.data.objects[c.a.ACTOR] for m in ob.modifiers if m.type=='ARMATURE')
 c.a.verify_protected(protected);return out

checks=check('candidate');c.a.frame(1);out=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r102/Mameluke_R102_Lamellar_Original_Wrist_Preview.blend');assert not out.exists();out.parent.mkdir(parents=True,exist_ok=True);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out));digest=c.a.g.sha(out);bpy.ops.wm.open_mainfile(filepath=str(out));reopened=check('saved/reopened')
receipt={'scene':str(out),'scene_sha256':digest,'current_source':S,'approved_lamellar_source':{'scene':A['scene'],'sha256':A['scene_sha256'],'palette':'ruddy_gold'},'lamellar_body':rows,'horse_material_bindings':changed,'hidden_scale_meshes':c.ARMOR,'all_original_protected_data':counts,'source_vs_candidate_phases':checks,'saved_reopened_phases':reopened,'coverage':'Static lamellar appearance preview on complete original R101 idle carrier; nine source/gear/hand comparison phases, not a full lamellar contact/motion certification.','author_review':'pending','installed':False};(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print('## Lamellar native saved/reopened; original hand and pose retained',digest,flush=True)
