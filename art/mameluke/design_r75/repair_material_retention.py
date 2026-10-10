"""Recover only dropped unused materials, audit exact already baked motion."""
from pathlib import Path
import sys,json
import bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import gallop as a
x=a.prepare();names={k:x[k].name for k in ['rig','horse','lance','saber','patch']};derived_names={n:o.name for n,o in x['derived'].items()};source_materials=x['protected_materials'];source_actions=x['protected_actions'];source_meshes=x['protected_meshes'];samples=np.load(H/'bake_samples.npz');phases=samples['phases'];assert len(phases)==65
failed=a.O/'Mameluke_R75_Forward_Lance_Gallop_Review.blend';failed_sha=a.sha(failed);bpy.ops.wm.open_mainfile(filepath=str(failed));missing=[n for n in source_materials if n not in bpy.data.materials];assert missing,'Actual original failed material disappearance was not reproduced'
(H/'material_retention_red.json').write_text(json.dumps({'failed_native_scene':str(failed),'failed_native_sha256':failed_sha,'missing_original_materials':missing,'protected_original_materials':source_materials,'failed_programs_logs':'Local failure_material_orphan','installed':False},indent=2),encoding='utf-8');print('## actual material preservation RED',missing,flush=True)
with bpy.data.libraries.load(a.I['sources']['approved_idle']['scene'],link=False) as (src,dst):dst.materials=list(missing)
for n,m in zip(missing,dst.materials):assert m.name==n and a.c.material_hash(m)==source_materials[n],n
for n in source_materials:bpy.data.materials[n].use_fake_user=True
out=a.O/'Mameluke_R75_Forward_Lance_Gallop_MaterialsPreserved_Review.blend';assert not out.exists();bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True);digest=a.sha(out);bpy.ops.wm.open_mainfile(filepath=str(out));s=bpy.context.scene;x['scene']=s
for k,n in names.items():x[k]=bpy.data.objects[n]
x['derived']={n:bpy.data.objects[name] for n,name in derived_names.items()};reopened=[];actual_checks=[];geometry=[];gait_equivalence=[]
for j,f in enumerate(phases):
 frame=float(f)+1;s.frame_set(int(frame),subframe=frame%1);bpy.context.view_layer.update();row={'frame':frame}
 for key,k in [('rider','rig'),('horse','horse')]:row[key]=a.matrix_error([b.matrix_basis for b in x[k].pose.bones],samples[key][j])
 for key,k in [('rig_world','rig'),('horse_world','horse'),('lance','lance'),('saber','saber')]:row[key]=a.matrix_error(x[k].matrix_world,samples[key][j])
 row['coverage']=a.matrix_error(a.bulk_surface.surface(x['patch'])[0],samples['patch_evaluated'][j]);reopened.append(row);assert max(v for k,v in row.items() if k!='frame')<2e-5,row
 check=a.check(x,float(f),apply_pose=False);actual_checks.append(check);assert not check['failed'],check
 p=float(f)%32;i=int(p);u=p-i;err={}
 for n,ob in x['derived'].items():
  expected=(x['cache'][n][i]*(1-u)+x['cache'][n][i+1]*u) if f<32 else x['cache'][n][32];q=np.array([v.co[:] for v in ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]);err[n]=a.matrix_error(q,expected)
 geometry.append({'frame':frame,'maximum_source_surface_error_m':max(err.values())});assert max(err.values())<2e-5,err
 if f<32 and f%1==0:gait_equivalence.append({'phase':float(f),'original_torso_matrix_error':a.matrix_error(x['horse'].matrix_world@x['horse'].pose.bones['Torso2'].matrix,x['torso'][int(f)])})
 if f%8==0:print('## reopened complete material-preserved motion audited',f,flush=True)
assert max(r['original_torso_matrix_error'] for r in gait_equivalence)<2e-5
for n,h in source_meshes.items():
 if n!=names['patch']:assert a.c.mesh_hash(bpy.data.objects[n])==h,('Protected source mesh changed',n)
for n,h in source_materials.items():assert a.c.material_hash(bpy.data.materials[n])==h,('Protected original shader changed',n)
for n,v in source_actions.items():
 ac=bpy.data.actions[n];assert [(fc.data_path,fc.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in fc.keyframe_points]) for fc in ac.fcurves]==v,('Protected original action changed',n)
result={'scene':str(out),'scene_sha256':digest,'request':a.I['request'],'fps':40,'frames':[1,33],'period_seconds':.8,'captured_half_phases':65,'source_checks':actual_checks,'checks_origin':'Final saved equipped audit with65 samples and exact equality to the earlier full65 captured source-pose arrays; source_checks aliases actual_saved_geometry_checks, not a second independent run.','gait_torso_equivalence':gait_equivalence,'reopened_pose_comparisons':reopened,'actual_saved_geometry_checks':actual_checks,'exact_source_horse_surface_checks':geometry,'original_finger_count':len(x['fingers']),'raw_meshes_materials_source_actions_preserved':True,'material_retention':{'failed_scene':str(failed),'failed_scene_sha256':failed_sha,'restored_exact_source_unused_materials':missing,'original_material_count':len(source_materials),'original_material_shader_hashes':source_materials,'all_original_materials_native_fake_users':True},'exceptions':'Original raw horse surfaces retained hidden; exact derived source-stride shape-key copies displayed. Dedicated coverage patch uses live-fit keys. R67 guarded ready arm and rigid lance mount; no fingers edited.','source_stride_limit':'Original R51j rear cloth end/wrap seam retained. No cloth re-simulation/body flattening; source sample32 preserved.','author_review':'pending','installed':False}
(H/'scene_receipt.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print('## complete original-material preservation GREEN',digest,flush=True)
