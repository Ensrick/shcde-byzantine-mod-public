from pathlib import Path
import bpy,sys,json,hashlib,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(H.parent/'shield_collision_r71')]
import gear_kit as gk,common as c
from contact_geometry import crossing_pairs
read=lambda p:json.loads(p.read_text(encoding='utf8'))
rec=read(H/'medium_d_receipt.json');p=R/rec['candidate'];assert c.sha(p)==rec['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene
original=read(H.parent/'current_shield_lance_r103/checks.json');expected=read(H.parent/'current_shield_lance_r103/_work/original_evaluated_signatures.json');assert len(expected)==201
body_names=original['body_surfaces'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones
parts=[bpy.data.objects[n] for n in rec['parts']];out={'candidate_sha256':rec['candidate_sha256'],'source_sha256':rec['source_sha256'],'phases':201,'native_actor_fidelity_exact':True,'hard_board_crossings':[],'rear_hardware_crossings':[],'grip_errors_m':[]}
baseline_path=R/rec['rein_route']['baseline_eval'];assert c.sha(baseline_path)==rec['rein_route']['baseline_eval_sha256'];baseline_reins=np.load(baseline_path)['world'];assert len(baseline_reins)==201
out.update(rein_anchored_and_opposite_errors_m=[],rein_body_crossings=[])

def contacts(v,t,surfaces):
 lo=v[np.unique(t)].min(0);hi=v[np.unique(t)].max(0);tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True);ans={}
 for n,(bv,bt) in surfaces.items():
  used=bv[np.unique(bt)]
  if np.any(hi<used.min(0)) or np.any(used.max(0)<lo):continue
  other=BVHTree.FromPolygons(bv.tolist(),bt.tolist(),all_triangles=True);pairs=crossing_pairs(v,t,bv,bt,tree.overlap(other))
  if pairs:ans[n]=pairs
 return ans
for half in range(201):
 f=half/2;s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();surfaces={n:gk.world_mesh(bpy.data.objects[n]) for n in body_names};actual={}
 for n in ['Shared_Humanoid_CC0_Rig','AnimalArmature']:
  ob=bpy.data.objects[n];a=np.array([np.array(ob.matrix_world@b.matrix) for b in ob.pose.bones],dtype=np.float64);actual[n]=hashlib.sha256(a.tobytes()).hexdigest()
 for n in ['Cataphract_Shield','Cataphract_Lance','Cataphract_Mace']:actual[n]=hashlib.sha256(np.array(bpy.data.objects[n].matrix_world,dtype=np.float64).tobytes()).hexdigest()
 for n,(v,t) in surfaces.items():actual[n]=hashlib.sha256(v.tobytes()+t.tobytes()).hexdigest()
 rein_name=rec['rein_route']['object'];ref=dict(expected[half]);actual.pop(rein_name);ref.pop(rein_name)
 assert actual==ref,(f,'Protected original actor/motion changed')
 rv,rt=surfaces[rein_name];baseline=baseline_reins[half];ids=list(range(290))+list(range(556,564))
 out['rein_anchored_and_opposite_errors_m'].append(float(np.max(np.abs(rv[ids]-baseline[ids]))))
 targets={n:q for n,q in surfaces.items() if n not in [rein_name,'Cataphract_R10_Team_Leather_Bridle','Cataphract_R6_Curved_Pommel']}
 q=contacts(rv,rt,targets)
 if q:out['rein_body_crossings'].append({'frame':f,'crossings':q})
 for ob in parts:
  v,t=gk.world_mesh(ob);ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());ev.data.calc_loop_triangles();tr=ev.data.loop_triangles;assert len(tr)==len(t)
  hard=np.array([not any(k in ev.data.materials[ev.data.polygons[x.polygon_index].material_index].name for k in ['Straps','Pad']) for x in tr])
  for mask,key in [(hard,'hard_board_crossings'),(~hard,'rear_hardware_crossings')]:
   if not mask.any():continue
   q=contacts(v,t[mask],surfaces)
   if q:out[key].append({'frame':f,'object':ob.name,'crossings':q})
 root=bpy.data.objects[rec['anchor']];grip=Vector(rec['grip_feature_original_shield_local']);grip.y+=rec['board_outward_offset_m']/float(sum(bpy.data.objects['Cataphract_Shield'].matrix_world.to_scale())/3)
 got=root.matrix_world@grip;want=rig.matrix_world@pb['hand_l'].matrix@Vector(rec['palm_target_original_hand_local']);out['grip_errors_m'].append((got-want).length)
 if half%50==0:print('## R105D complete equipped check phase',f,'board crossings',len(out['hard_board_crossings']),flush=True)
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in rec['original_meshes'].items() if n not in rec['declared_changed_meshes']);assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in rec['declared_changed_meshes'].items());assert all(c.material_hash(bpy.data.materials[n])==v for n,v in rec['original_materials'].items());assert c.sha(R/rec['source'])==rec['source_sha256'];assert max(out['grip_errors_m'])<3e-6
assert max(out['rein_anchored_and_opposite_errors_m'])<2e-6;assert not out['rein_body_crossings'];assert not out['hard_board_crossings']
out['limits']='Actual finite surface crossings at integer/half phases; original rider/horse/fist/weapon/cloth exact except declared loose rein; opposite rein and eight endpoint rings checked explicitly against complete native source fingerprints. Rear strap/arm contact reported separately, not treated as hard-board clearance. Named grip target identifies preserved fist channel, not clinical grip certification. No live/game acceptance.'
(H/'medium_d_checks.json').write_text(json.dumps(out,indent=2)+'\n');print('## R105D check complete hard board',len(out['hard_board_crossings']),'rear hardware',len(out['rear_hardware_crossings']),flush=True)
