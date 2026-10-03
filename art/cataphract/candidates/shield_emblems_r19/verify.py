import bpy,sys,json,math,numpy as np,hashlib
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_emblems_r19'
sys.path[:0]=[str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/tools')]
import common as c,gear_kit as gk
rec=json.loads((OUT/'manifest.json').read_text());p=rec['protected'];results=[]
assert c.sha(R/rec['source'])==rec['source_sha256']
for v in rec['variants']:
 assert c.sha(R/v['scene'])==v['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(R/v['scene']))
 for n,h in p['meshes'].items():assert c.mesh_hash(bpy.data.objects[n])==h,n
 for n,h in p['rigs'].items():assert c.rig_hash(bpy.data.objects[n])==h,n
 for n,h in {**p['materials'],**rec['materials']}.items():assert c.material_hash(bpy.data.materials[n])==h,n
 for n,s in p['states'].items():
  actual=c.state(bpy.data.objects[n])
  if n==rec['hidden_original']:
   assert actual['hide_render'] and actual['hide_viewport'];actual['hide_render']=s['hide_render'];actual['hide_viewport']=s['hide_viewport']
  assert c.digest(actual)==c.digest(s),n
 for pat,q in rec['patterns'].items():
  ob=bpy.data.objects[q['new_object']];assert c.mesh_hash(ob)==q['mesh_sha256']
  assert ob.hide_render==(pat!=v['pattern']) and ob.hide_viewport==(pat!=v['pattern'])
 ob=bpy.data.objects[v['paint_object']];board=bpy.data.objects['Cataphract_Shield']
 assert ob.parent==board and ob.data.materials[0].name==v['material']
 assert not ob.get('team_colour') and not ob.data.materials[0].get('team_colour');assert board.data.materials[0].get('team_colour')
 image=bpy.data.materials['Cataphract_Hoplite_Chi_Rho_Paint_R19'].node_tree.nodes['Original_Hoplite_Chi_Rho'].image
 assert hashlib.sha256(image.packed_file.data).hexdigest()==rec['source_art']['chi_rho']['sha256']
 assert c.sha(R/rec['source_art']['cross_bs']['path'])==rec['source_art']['cross_bs']['sha256']
 co,tr=gk.world_mesh(ob);base=np.array([list(board.matrix_world.inverted()@Vector(x)) for x in co]);drifts=[]
 for angle in range(8):
  bpy.data.objects['Review_Turntable'].rotation_euler.z=math.radians(angle*45);bpy.context.view_layer.update();co,tr=gk.world_mesh(ob)
  q=np.array([list(board.matrix_world.inverted()@Vector(x)) for x in co]);drifts.append(float(np.linalg.norm(q-base,axis=1).max()))
 assert max(drifts)<.000002
 results.append({'pattern':v['pattern'],'scene_sha256':v['scene_sha256'],'preserved_counts':{k:len(x) for k,x in p.items()},'eight_facing_board_local_drift_m':drifts,'paint_team_colour':False,'board_team_colour':True,'exact_packed_chi_rho_source':True,'cross_source_hash_verified':True})
 print('## verified Hoplite emblem',v['pattern'],max(drifts),flush=True)
(OUT/'saved_checks.json').write_text(json.dumps({'variants':results,'coverage':'Original geometry/UV/weights, rigs, materials and object states unchanged except old paint hidden. Source motif identity and rigid board-follow checked; no complete action, cloth or runtime/export check.','author_review':'pending','installed':False},indent=2))
