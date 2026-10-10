"""Separate bounded hind-barding skin probe; no rider/gait/material edits."""
from pathlib import Path
import sys,ast,json
import bpy,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import walk as a
S=json.loads((H/'scene_receipt.json').read_text());assert a.sha(S['scene'])==S['scene_sha256'];P=a.O/'hind_trunk_trial';P.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;horse=bpy.data.objects['AnimalArmature'];hind=bpy.data.objects['Cataphract_R7_Hind_Quarter_Armor'];actual_walk=horse.animation_data.action
text=(a.R/'art/cataphract/review/walk_current_r49/barding.py').read_text();node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='install');code=ast.get_source_segment(text,node).replace("['Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor']","['Cataphract_R7_Hind_Quarter_Armor']");assert "for name in ['Cataphract_R7_Hind_Quarter_Armor']:" in code
env=dict(globals(),TRUNK={'Body','Torso','Torso2','Torso3','Back'});exec(compile(code,str(a.R/'art/cataphract/review/walk_current_r49/barding.py'),'exec'),env)
source_idle='Mameluke_R74_Relaxed_lance_AnimalArmature';assert source_idle in bpy.data.actions
horse.animation_data.action=bpy.data.actions[source_idle];s.frame_set(1);bpy.context.view_layer.update();before=np.array(a.old.bulk_surface.surface(hind)[0]);repair=env['install'](horse);after=np.array(a.old.bulk_surface.surface(hind)[0]);reference_fit_error=float(np.abs(before-after).max());assert reference_fit_error<2e-5,reference_fit_error
horse.animation_data.action=actual_walk;rows=[]
T=(H/'saved_contacts.py').read_text();node=next(n for n in ast.parse(T).body if isinstance(n,ast.FunctionDef) and n.name=='legs');env2=dict(globals());exec(compile(ast.get_source_segment(T,node),str(H/'saved_contacts.py'),'exec'),env2)
for phase in np.arange(0,32.5,.5):
 f=phase+1;s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();q,u=env2['legs']();v,t=a.old.bulk_surface.surface(hind);v=np.array(v);t=np.array(t,dtype=np.int32);pairs=BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True));count=a.old.crossing_pairs(q,u,v,t,pairs);rows.append(dict(phase=float(phase),surface_crossings=count))
 if phase%4==0:print('## original-rest-preserving hind trunk probe',phase,count,flush=True)
report=dict(source_scene_sha256=S['scene_sha256'],source_idle_reference_action=source_idle,source_helper_sha256=a.sha(a.R/'art/cataphract/review/walk_current_r49/barding.py'),original_idle_evaluated_surface_max_error_m=reference_fit_error,changed_vertices=repair[0]['changed_vertices'],fallback_vertices=repair[0]['fallback_vertices'],coordinate_compensation_error=repair[0]['protected_rest_fit_error'],checks=rows,failed=[r for r in rows if r['surface_crossings']],scope='Original evaluated idle surface preserved; fold leg-driven weights into original torso/back groups on hind panel only. Skin repair, no new native cloth solve. Original source/gait/rider/materials protected.',author_review='pending',installed=False)
s.frame_set(1);out=P/'Mameluke_R81b_Walk_Hind_Trunk_Trial.blend';assert not out.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True);report.update(scene=str(out),scene_sha256=a.sha(out));(H/'hind_trunk_trial.json').write_text(json.dumps(report,indent=2));print('## hind repair trial saved, failed samples',len(report['failed']),flush=True)
