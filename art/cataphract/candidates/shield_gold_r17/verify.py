import bpy,sys,json
from pathlib import Path
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_gold_r17'
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'))
import common as c
rec=json.loads((OUT/'manifest.json').read_text());checks=[]
for v in rec['variants']:
 assert c.sha(R/v['source'])==v['source_sha256']
 assert c.sha(R/v['scene'])==v['scene_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(R/v['scene']));p=v['protected']
 for n,h in p['meshes'].items():assert c.mesh_hash(bpy.data.objects[n])==h,n
 for n,h in p['rigs'].items():assert c.rig_hash(bpy.data.objects[n])==h,n
 for n,h in p['materials'].items():assert c.material_hash(bpy.data.materials[n])==h,n
 for n,s in p['states'].items():
  actual=c.state(bpy.data.objects[n])
  if n==v['paint_object']:
   assert actual['materials']==[['OBJECT',v['gold_material']]] or actual['materials']==[('OBJECT',v['gold_material'])]
   actual['materials']=s['materials']
  assert c.digest(actual)==c.digest(s),n
 ob=bpy.data.objects[v['paint_object']];mat=ob.material_slots[0].material
 assert c.material_hash(mat)==v['gold_material_sha256']
 assert ob.get('team_colour') is False and mat.get('team_colour') is False
 assert bool(bpy.data.objects['Cataphract_Shield'].data.materials[0].get('team_colour'))
 # Compare node graph exactly after normalizing only the authorized color inputs.
 normalized=mat.copy();original=bpy.data.materials[v['source_material']]
 normalized.node_tree.nodes['tint'].inputs[7].default_value=original.node_tree.nodes['tint'].inputs[7].default_value
 normalized.diffuse_color=original.diffuse_color
 assert c.material_hash(normalized)==c.material_hash(original)
 bpy.data.materials.remove(normalized)
 checks.append({'pattern':v['pattern'],'scene_sha256':v['scene_sha256'],
  'preserved_counts':{k:len(x) for k,x in p.items()},'all_original_meshes_uv_weights':True,
  'all_original_rigs_states_materials':True,'only_slot_override':v['paint_object'],
  'gold_paint_team_colour':False,'board_team_colour':True,
  'node_graph_identical_except_tint':True})
 print('## verified gold-yellow',v['pattern'],flush=True)
(OUT/'saved_checks.json').write_text(json.dumps({'variants':checks,'coverage':'Reopened saved scenes: exact geometry/UV/weights, rig pose/rest, object state and original materials; private paint color and material-slot override only. No new motion, cloth or runtime/export verification.','author_review':'pending','installed':False},indent=2))
