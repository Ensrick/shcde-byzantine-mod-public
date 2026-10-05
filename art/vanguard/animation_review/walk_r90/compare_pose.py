"""Source-versus-candidate unaffected pose/mount motion at intermediate frames."""
import bpy,json,sys,gc,hashlib
from pathlib import Path
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((HERE/'manifest.json').read_text());assert sha(m['source_scene'])==m['source_sha256'];assert sha(m['scene'])==m['sha256']
expected=[];coverage=[]
for label,path,action in [('source',m['source_scene'],json.loads((HERE.parent/'walk_r87/manifest.json').read_text())['action']),('candidate',m['scene'],m['action'])]:
 bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();bpy.ops.wm.open_mainfile(filepath=path);rig=bpy.data.objects[m['rig']];ac.play(rig,bpy.data.actions[action]);ps=rig.pose.bones
 permitted={'upperarm_l','lowerarm_l','hand_l'}|{n for n in ps.keys() if n.endswith('_l') and n.startswith(('thumb_','index_','middle_','ring_','pinky_'))}
 names=sorted(set(ps.keys())-permitted)
 if label=='source':coverage=names
 else:assert names==coverage
 max_error=0
 for i in range(161):
  f=1+i*.5;bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();actual={n:ps[n].matrix.copy() for n in names};actual['Sword world']=bpy.data.objects['Vanguard_Sword'].matrix_world.copy()
  if label=='source':expected.append({n:[list(r) for r in mat] for n,mat in actual.items()})
  else:
   for n,mat in actual.items():max_error=max(max_error,max(abs(a-b) for ra,rb in zip(mat,expected[i][n]) for a,b in zip(ra,rb)))
 if label=='candidate':
  report={'sha256':m['sha256'],'source_sha256':m['source_sha256'],'samples':161,'unrelated_bones':coverage,'compared_sword_world_motion':True,'maximum_matrix_error':max_error,'allowed_changes':'Left upper arm, forearm and hand; their finger descendants move rigidly with the original local finger poses. All other evaluated bone matrices and sword world matrices compared.'};(HERE/'unchanged_motion_checks.json').write_text(json.dumps(report,indent=2)+'\n');assert max_error<3e-5,(max_error,coverage);print('## R90 unaffected full pose and sword motion match R87',max_error,flush=True)

