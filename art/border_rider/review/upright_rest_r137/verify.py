"""Independent saved/reopened native action, source-motion and contact checks."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/border_rider/review/equipment_idle_r136'),str(R/'art/border_rider/candidates/shared_mount')]
import propagate as g,verify_rear_draw_r124 as protection,victory_r52 as ref
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
records=[json.loads((O/(k+'_native_receipt.json')).read_text()) for k in ('lift','relaxed')]
source=R/records[0]['source'];assert sha(source)==records[0]['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));before=protection.inventory();actions=g.actions()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
changed=set(ref.SETUP['controls'].values());assert len(changed)==4
fingers={b.name:b.matrix_basis.copy() for b in rig.pose.bones if b.name.startswith(('index_','middle_','ring_','pinky_','thumb_'))}
phases={};roundtrip=[];structure={o.name:g.mesh_digest(o) for o in bpy.data.objects if o.type=='MESH'}
for f in np.arange(1,321.1,.5):
 bpy.context.scene.frame_set(int(f),subframe=f%1)
 body={b.name:np.array(b.matrix_basis) for b in rig.pose.bones};raw={b.name:np.array(b.matrix) for b in horse.pose.bones};hb={b.name:b.matrix_basis.copy() for b in horse.pose.bones}
 # Independently expose the source's documented Matrix -> native channel
 # serialization roundtrip before testing candidate FK. Raw basis comparison
 # remains separately guarded, as do all actual limb/rig constraints.
 for b in horse.pose.bones:b.matrix_basis=hb[b.name]
 bpy.context.view_layer.update();canonical={b.name:np.array(b.matrix) for b in horse.pose.bones}
 roundtrip.append(max(float(np.abs(raw[n]-m).max()) for n,m in canonical.items()))
 phases[float(f)]=(body,canonical,{n:np.array(m) for n,m in hb.items()})
results=[];joins=[]
for rec in records:
 p=R/rec['candidate'];assert sha(p)==rec['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p))
 sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];spear=bpy.data.objects['BR_Spear']
 assert before==protection.inventory()
 assert all(g.mesh_digest(bpy.data.objects[n])==h for n,h in structure.items())
 assert all(g.actions()[n]==h for n,h in actions.items())
 rows=[]
 for f in np.arange(1,rec['frame_range'][1]+.1,.5):
  sc.frame_set(int(f),subframe=f%1);phase=(f-1+rec['source_phase_offset'])%320+1;basis,hm,hb=phases[float(phase)]
  protected=max(float(np.abs(np.array(b.matrix_basis)-basis[b.name]).max()) for b in rig.pose.bones if b.name not in changed)
  horse_basis=max(float(np.abs(np.array(b.matrix_basis)-hb[b.name]).max()) for b in horse.pose.bones)
  horse_error=max(float(np.abs(np.array(b.matrix)-hm[b.name]).max()) for b in horse.pose.bones)
  fingers_error=max(float(np.abs(np.array(rig.pose.bones[n].matrix_basis)-np.array(m)).max()) for n,m in fingers.items())
  ref.jab.r.controls.validate_structure(rig,ref.SETUP)
  assert protected<5e-6 and horse_error<5e-6 and fingers_error<5e-6 and horse_basis<5e-6,(rec['id'],f,protected,horse_error,fingers_error)
  rows.append(dict(frame=float(f),protected_basis_error=protected,horse_matrix_error=horse_error,fingers_error=fingers_error,horse_original_basis_error=horse_basis))
 sc.frame_set(rec['frame_range'][1] if rec['id']=='lift' else 1)
 joins.append({b.name:np.array(b.matrix).tolist() for ob in (rig,horse) for b in ob.pose.bones})
 results.append(dict(id=rec['id'],candidate_sha256=rec['candidate_sha256'],source_original_actions=len(actions),protected_mesh_records=len(structure),samples=rows))
 print('## R137 reopened source fidelity',rec['id'],len(rows),flush=True)
join=max(float(np.abs(np.array(joins[0][n])-np.array(m)).max()) for n,m in joins[1].items());assert join<5e-6,join
(O/'reopened_audit.json').write_text(json.dumps(dict(results=results,source_identity_matrix_roundtrip_max=max(roundtrip),complete_lift_to_idle_join_matrix_error=join,author_review='pending',installed=False),indent=2)+'\n')
