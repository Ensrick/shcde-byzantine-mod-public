"""Saved source RED/candidate GREEN direction and exact protected-motion checks."""
import bpy,hashlib,json,sys,ast,gc,math
import numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
# Reuse the reviewed snapshot definitions without running another case's entry.
helper=HERE.parent/'javelin_sprint_counts_r117/verify.py'
tree=ast.parse(helper.read_text())
defs=ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('freeze','props','action_hash','snapshot')],type_ignores=[])
exec(compile(defs,str(helper),'exec'))
m=json.loads((HERE/'manifest.json').read_text());records={};snaps={}
for label,path,digest in [('source',m['source_scene'],m['source_sha256']),('candidate',m['scene'],m['sha256'])]:
 assert sha(path)==digest
 bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();bpy.ops.wm.open_mainfile(filepath=path)
 rig=bpy.data.objects[m['rig']];ac.play(rig,bpy.data.actions[m['action']]);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 snaps[label]=snapshot()
 o=bpy.data.objects['Vanguard_Kite_Shield'];vs=[v.co for v in o.data.vertices]
 zlo=min(v.z for v in vs);zhi=max(v.z for v in vs)
 tip=sum((v for v in vs if v.z<zlo+.005),Vector())/sum(v.z<zlo+.005 for v in vs)
 top=sum((v for v in vs if v.z>zhi-.005),Vector())/sum(v.z>zhi-.005 for v in vs)
 # Shape calibration, independent of the candidate's transform.
 # The rounded broad end also has a narrow apex. Measure the whole upper
 # 12 cm band, rather than incorrectly treating its topmost vertex as width.
 width=max(v.x for v in vs if v.z>zhi-.12)-min(v.x for v in vs if v.z>zhi-.12)
 assert zhi-zlo>1.1 and abs(tip.x)<.04 and width>.3,(zlo,zhi,list(tip),width)
 rows=[]
 for i in range(169):
  f=1+i*.5;bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
  pose={n:[list(r) for r in p.matrix] for n,p in rig.pose.bones.items()}
  sword=[list(r) for r in bpy.data.objects['Vanguard_Sword'].matrix_world]
  up=(o.matrix_world@top-o.matrix_world@tip).z
  rows.append({'frame':f,'tip_below_top_m':up,'upright':up>.4,'bones':pose,'sword_world':sword})
 records[label]=rows
 assert sha(path)==digest
source=snaps['source'];cand=snaps['candidate']
allowed={'rotation_euler','rotation_quaternion','rotation_axis_angle'}
for name in source['objects']:
 if name=='Vanguard_Kite_Shield':
  for d in (source,cand):
   d['objects'][name].pop('basis')
   for k in allowed:d['objects'][name]['props'].pop(k,None)
assert source==cand,'Unintended protected object/mesh/material/action change'
assert all(not r['upright'] for r in records['source']),'Baseline RED not reproduced'
assert all(r['upright'] for r in records['candidate']),'Candidate direction failure'
assert all(a['bones']==b['bones'] and a['sword_world']==b['sword_world'] for a,b in zip(records['source'],records['candidate'])),'Protected motion drift'
report={'source_sha256':m['source_sha256'],'sha256':m['sha256'],'baseline_red':True,'candidate_green':True,'samples':169,'all_66_bone_matrices_and_sword_world_exact':True,'all_protected_snapshot_data_exact':True,'tip_local':list(tip),'top_local':list(top),'min_candidate_tip_below_top_m':min(r['tip_below_top_m'] for r in records['candidate']),'active_action_hashes':cand['actions'],'rows':{k:[{n:v for n,v in r.items() if n not in ('bones','sword_world')} for r in rows] for k,rows in records.items()},'limits':'Semantic upright check for this standing cheer only; contact/attachment reviewed separately. No game/export evidence.'}
(HERE/'preservation_direction.json').write_text(json.dumps(report,indent=2)+'\n')
print('R119: source RED, candidate GREEN; 169 complete poses and sword exactly preserved')
