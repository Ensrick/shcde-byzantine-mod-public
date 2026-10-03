import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/leather_tack_r10'
sys.path[:0]=[str(HERE),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/tools')]
import model,common as c,gear_kit as gk
rec=json.loads((OUT/'manifest.json').read_text());spec=rec['contract'];assert c.sha(R/rec['scene'])==rec['sha256'] and c.sha(R/spec['source'])==spec['source_sha256']
for n,h in rec['protected_meshes'].items():assert c.mesh_hash(bpy.data.objects[n])==h,n
for n,s in rec['protected_states'].items():
 wanted=dict(s)
 if n in rec['hidden']:wanted['hide_render']=True;wanted['hide_viewport']=True
 assert c.digest(c.state(bpy.data.objects[n]))==c.digest(wanted),n
for n,h in rec['protected_rigs'].items():assert c.rig_hash(bpy.data.objects[n])==h,n
for n,h in rec['protected_materials'].items():assert c.material_hash(bpy.data.materials[n])==h,n
blockers=['Kenchoo_Body_CC0_Gaits_PROOF','Kenchoo_Sphere','Kenchoo_Sphere.001',model.HEAD,model.NECK,model.FRONT,model.HIND,
 'Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Varangian_Gloved_Hands_R2']
trees={n:gk.world_bvh(bpy.data.objects[n]) for n in blockers};parts={}
for n in rec['new_objects']:
 ob=bpy.data.objects[n];assert not ob.hide_render and not ob.hide_viewport;co,tr=gk.world_mesh(ob)
 assert len(np.unique(tr))>100;tree=gk.world_bvh(ob);contacts={b:len(tree.overlap(t)) for b,t in trees.items()}
 assert not any(contacts.values()),(n,contacts)
 parts[n]={'used_vertices':len(np.unique(tr)),'triangles':len(tr),'contacts':contacts}
for old in model.OLD_BLINDERS:assert c.mesh_hash(bpy.data.objects[old])==c.mesh_hash(bpy.data.objects[old.replace('R9','R10')])
rig=bpy.data.objects['AnimalArmature'];bridle=bpy.data.objects[model.BRIDLE];semantic={}
for label,report in rec['fitting']['bridle_regions'].items():
 group=bridle.vertex_groups['R10_'+label];ids=[v.index for v in bridle.data.vertices if any(g.group==group.index and g.weight>.9 for g in v.groups)]
 assert len(ids)==report['vertices'] and len(ids)>500;semantic[label]=len(ids)
team=bpy.data.materials[rec['fitting']['team_material']];assert team.get('team_colour') and team.get('equipment_region')=='horse_head_bridle_only'
assert np.allclose(team.node_tree.nodes['R10_Team_Tint'].outputs[0].default_value[:3],model.RED)
for m in [rec['fitting']['brown_material'],rec['fitting']['hem_material']]:
 mat=bpy.data.materials[m];assert not mat.get('team_colour');bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
 assert not bs.inputs['Metallic'].is_linked and bs.inputs['Metallic'].default_value==0
bindings={}
for n,target in [(model.REINS,'Kenchoo_Body_CC0_Gaits_PROOF'),('Cataphract_R10_Front_Leather_Hem',model.FRONT),('Cataphract_R10_Hind_Leather_Hem',model.HIND)]:
 mods=[m for m in bpy.data.objects[n].modifiers if m.type=='SURFACE_DEFORM'];assert len(mods)==1 and mods[0].is_bound and mods[0].target.name==target
 bindings[n]={'bound':True,'target':target}
# Verify saved native attachments under eight facing rotations; no construction callback.
def local_samples():
 inv=rig.matrix_world.inverted();out={}
 for n in rec['new_objects']:
  co,tr=gk.world_mesh(bpy.data.objects[n]);out[n]=np.array([list(inv@Vector(p)) for p in co[np.unique(tr)]])
 return out
initial=local_samples();turn=bpy.data.objects['Review_Turntable'];old=turn.rotation_euler.copy();facing_drift=0
for i in range(8):
 turn.rotation_euler.z=old.z+math.radians(i*45);bpy.context.view_layer.update()
 for n,co in local_samples().items():
  assert co.shape==initial[n].shape;delta=float(abs(co-initial[n]).max());facing_drift=max(facing_drift,delta)
assert facing_drift<5e-6,facing_drift
turn.rotation_euler=old;bpy.context.view_layer.update()
protected={o.name:gk.world_mesh(o)[0] for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.name in rec['protected_meshes']}
gap,_=c.gap(gk,c.HIND);bpy.ops.wm.open_mainfile(filepath=str(R/spec['source']));drifts={}
for n,co in protected.items():
 source=gk.world_mesh(bpy.data.objects[n])[0];assert source.shape==co.shape
 delta=float(abs(co-source).max());assert delta==0.,(n,delta);drifts[n]=delta
source_gap,_=c.gap(gk,c.HIND);assert source_gap==gap
report={'source_meshes_preserved':len(rec['protected_meshes']),'source_rigs_materials_assignments_preserved':True,'unchanged_visible_meshes':len(drifts),
 'maximum_protected_coordinate_drift_m':max(drifts.values()),'approved_R7_gap_m':gap,'new_parts':parts,'bridle_regions':semantic,
 'native_surface_bindings':bindings,'eight_facing_maximum_local_drift_m':facing_drift,
 'team_color_assignment':'New 3D bridle material only; copied blinders and hem remain brown/nonmetallic',
 'coverage':spec['coverage'],'author_review':'pending','installed':False,'remaining_limits':'Static fit and eight-facing attachment test. Head/neck gait motion, combat, deaths, cloth and production atlas routing remain unvalidated.'}
(OUT/'saved_checks.json').write_text(json.dumps(report,indent=2));print('## tack saved checks',json.dumps(report),flush=True)
