"""Saved static pose regression: original fists, guards, grip and outfit scope."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/reference_workflow/checks'),str(repo/'art/lord/animation_review/motion_safety_r16')]
import gear_kit as gk,compare_preservation as cp
from guard import constraints,matrix_values,require
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);candidate=Path(bpy.data.filepath);source=Path('C:/CodexArtBackups/lord-varangian/elbow_join_r21/candidate_v1/Lord_Elbow_Join_R21.blend')
fit=json.loads(Path('C:/CodexArtBackups/lord-varangian/compact_carry_r22/static_v4/fit.json').read_text());tailor=json.loads(Path('C:/CodexArtBackups/lord-varangian/compact_carry_r22/fitted_v3/tailor.json').read_text());changed={r['vertex'] for r in tailor['changed']}
cal=json.loads(Path('D:/CodexArtBackups/lord-varangian/diagonal_r1/body_r4/calibration.json').read_text());arm_controls={n for side in ['r','l'] for n in cal['native']['arm_'+side]['setup']['controls'].values()};arm_bones={n for side in ['r','l'] for n in cal['native']['arm_'+side]['bones']}
def capture():
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.context.scene.frame_set(240);bpy.context.view_layer.update()
 raw={}
 for o in bpy.data.objects:
  if o.type!='MESH':continue
  raw[o.name]=dict(vertices=np.array([v.co[:] for v in o.data.vertices]),topology=cp.digest([list(p.vertices) for p in o.data.polygons]),groups=cp.digest([[(g.group,g.weight) for g in v.groups] for v in o.data.vertices]),uv=cp.digest([[list(v.uv) for v in l.data] for l in o.data.uv_layers]),materials=[m.name if m else None for m in o.data.materials],poly_materials=[p.material_index for p in o.data.polygons])
 limits={p.name:constraints(p) for p in rig.pose.bones};basis={p.name:matrix_values(p.matrix_basis) for p in rig.pose.bones};rest={b.name:matrix_values(b.matrix_local) for b in rig.data.bones}
 actions={a.name:cp.digest([(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in cp.action_curves(a)]) for a in bpy.data.actions}
 arms=bpy.data.objects['Male_Peasant_Arms'];ev=arms.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();groups={g.index:g.name for g in arms.vertex_groups};fingers={}
 for side in ['r','l']:
  ids=[v.index for v in me.vertices if sum(g.weight for g in v.groups if groups[g.group]=='hand_'+side or (groups[g.group].endswith('_'+side) and groups[g.group].startswith(('thumb_','index_','middle_','ring_','pinky_'))))>.999]
  require(len(ids)>300,'Empty actual fist selection '+side)
  fingers[side]=dict(ids=ids,local=np.array([rig.pose.bones['hand_'+side].matrix.inverted()@rig.matrix_world.inverted()@ev.matrix_world@v.co for v in me.vertices if v.index in ids]))
 ev.to_mesh_clear()
 palms={side:np.array(rig.pose.bones['hand_'+side].matrix@Matrix(cal['palm_'+side])) for side in ['r','l']}
 surfaces={n:cp.digest(gk.world_mesh(bpy.data.objects[n])[0].tolist()) for n in ['Lord_R19_Idle_Native_Cloth_Replay','Lord_R14_Lamellar_Torso','Lord_R14_Belt','Lord_R14_Waist_Cushion']}
 chestv,chestf=gk.world_mesh(bpy.data.objects['Lord_R14_Lamellar_Torso']);chest=BVHTree.FromPolygons(chestv,chestf,all_triangles=True);contacts={}
 for name in ['Male_Peasant_Arms','Varangian_Armour_BG','Varangian_Armour_Torso','Lord_Mace']:
  v,f=gk.world_mesh(bpy.data.objects[name]);contacts[name]=len(chest.overlap(BVHTree.FromPolygons(v,f,all_triangles=True)))
 return dict(raw=raw,limits=limits,basis=basis,rest=rest,actions=actions,fists=fingers,palms=palms,surfaces=surfaces,contacts=contacts,rig_world=np.array(rig.matrix_world),mace=gk.world_mesh(bpy.data.objects['Lord_Mace'])[0])
c=capture();bpy.ops.wm.open_mainfile(filepath=str(source));b=capture();require(c['limits']==b['limits'] and c['rest']==b['rest'],'Native protection changed');require(c['actions']==b['actions'],'Original actions modified')
for n,row in b['raw'].items():
 other=c['raw'][n]
 for k in ['topology','groups','uv','materials','poly_materials']:require(other[k]==row[k],'Raw protected '+k+' changed '+n)
 delta=np.max(np.abs(other['vertices']-row['vertices']),axis=1)
 require(all(x<1e-8 for i,x in enumerate(delta) if n!='Varangian_Armour_Torso' or i not in changed),'Raw geometry changed outside sleeves '+n)
for n,v in b['basis'].items():
 if n not in arm_controls:require(max(abs(a-z) for a,z in zip(v,c['basis'][n]))<2e-6,'Non-control body/finger basis changed '+n)
require(c['surfaces']==b['surfaces'],'Chest, belt, waist or cape changed')
grip={};fist={};T=np.array(fit['weapon_rigid_delta'])
for side in ['r','l']:
 target=T@b['palms'][side];grip[side]=dict(position_mm=float(np.linalg.norm(target[:3,3]-c['palms'][side][:3,3])*1000),axis_error_deg=float(np.degrees(np.arccos(np.clip(target[:3,2]@c['palms'][side][:3,2],-1,1)))))
 require(grip[side]['position_mm']<.1 and grip[side]['axis_error_deg']<.1,'Actual saved palm lost shaft registration')
 require(c['fists'][side]['ids']==b['fists'][side]['ids'],'Fist mask selection changed')
 differences=np.linalg.norm(c['fists'][side]['local']-b['fists'][side]['local'],axis=1)*1000
 fist[side]=float(np.max(differences))
 (out/('fist_'+side+'_diagnostic.json')).write_text(json.dumps(dict(max_mm=fist[side],worst=[dict(vertex=b['fists'][side]['ids'][int(i)],mm=float(differences[i]),weights=[(bpy.data.objects['Male_Peasant_Arms'].vertex_groups[g.group].name,g.weight) for g in bpy.data.objects['Male_Peasant_Arms'].data.vertices[b['fists'][side]['ids'][int(i)]].groups]) for i in np.argsort(differences)[-12:]]),indent=2))
 require(fist[side]<.005,'Fist shape changed '+side+' '+str(fist[side]))
world_T=b['rig_world']@T@np.linalg.inv(b['rig_world'])
expected=(world_T@np.column_stack([b['mace'],np.ones(len(b['mace']))]).T).T[:,:3];mace_error=float(np.max(np.linalg.norm(expected-c['mace'],axis=1))*1000);require(mace_error<.01,'Actual mace not rigidly transported')
report=dict(status='Static pose review only; author pending',source=str(source),source_sha256=cp.sha_file(source),candidate=str(candidate),candidate_sha256=cp.sha_file(candidate),actual_saved_grips=grip,actual_fist_rigid_error_mm=fist,mace_surface_rigid_error_mm=mace_error,original_actions_preserved=len(b['actions']),native_limits_rest_fists_preserved=True,raw_scope_preserved=True,body_cape_exact=True,chest_contacts_before=b['contacts'],chest_contacts_candidate=c['contacts'],limits=['Static240 pose only; no complete animation candidate, native cloth rebake or in-game installation.','Whole-object triangle contacts include sewn shoulder/underarmor overlaps; counts disclosed rather than called collision-free.','Source palm transforms and actual full mace rigid transport verified; no clinical anatomical certificate.'])
(out/'audit.json').write_text(json.dumps(report,indent=2));print('## R22 static saved audit',json.dumps(report),flush=True)
