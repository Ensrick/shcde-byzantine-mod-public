import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_broad_r18'
sys.path[:0]=[str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/tools')]
import common as c,gear_kit as gk
rec=json.loads((OUT/'manifest.json').read_text());p=rec['protected'];results=[]
assert c.sha(R/rec['source'])==rec['source_sha256']
for v in rec['variants']:
 assert c.sha(R/v['scene'])==v['scene_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(R/v['scene']))
 for n,h in p['meshes'].items():assert c.mesh_hash(bpy.data.objects[n])==h,n
 for n,h in p['rigs'].items():assert c.rig_hash(bpy.data.objects[n])==h,n
 for n,h in {**p['materials'],**rec['materials']}.items():assert c.material_hash(bpy.data.materials[n])==h,n
 for n,s in p['states'].items():
  actual=c.state(bpy.data.objects[n])
  if n==rec['hidden_original']:
   assert actual['hide_render'] and actual['hide_viewport']
   actual['hide_render']=s['hide_render'];actual['hide_viewport']=s['hide_viewport']
  assert c.digest(actual)==c.digest(s),n
 for pat,q in rec['patterns'].items():
  ob=bpy.data.objects[q['new_object']]
  assert c.mesh_hash(ob)==q['mesh_sha256']
  assert ob.hide_render==(pat!=v['pattern']) and ob.hide_viewport==(pat!=v['pattern'])
  assert q['period']>q['old_period'] and q['repeat_density_reduction_percent']>20
 ob=bpy.data.objects[v['paint_object']];board=bpy.data.objects['Cataphract_Shield']
 assert ob.parent==board and ob.material_slots[0].material.name==v['material']
 assert not ob.get('team_colour') and not ob.material_slots[0].material.get('team_colour')
 assert board.data.materials[0].get('team_colour')
 co,tr=gk.world_mesh(ob);base=np.array([list(board.matrix_world.inverted()@Vector(x)) for x in co]);drifts=[]
 for angle in range(8):
  bpy.data.objects['Review_Turntable'].rotation_euler.z=math.radians(angle*45);bpy.context.view_layer.update()
  co,tr=gk.world_mesh(ob);q=np.array([list(board.matrix_world.inverted()@Vector(x)) for x in co]);drifts.append(float(np.linalg.norm(q-base,axis=1).max()))
 assert max(drifts)<.000002
 results.append({'pattern':v['pattern'],'color':v['color'],'scene_sha256':v['scene_sha256'],'preserved_counts':{k:len(x) for k,x in p.items()},'eight_facing_board_local_drift_m':drifts,'paint_team_colour':False,'board_team_colour':True})
 print('## verified broader',v['pattern'],v['color'],max(drifts),flush=True)
(OUT/'saved_checks.json').write_text(json.dumps({'variants':results,'coverage':'All original geometry/UV/weights, rigs, materials and object states unchanged except old paint hidden; broader paint mesh hashes and rigid attachment over eight facings. No complete action, cloth or runtime/export check.','author_review':'pending','installed':False},indent=2))
