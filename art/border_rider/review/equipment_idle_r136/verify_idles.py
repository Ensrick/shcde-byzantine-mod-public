"""Reopen native idles; verify anatomy preservation, sockets and saddle ends."""
import bpy,sys,json,hashlib
import numpy as np
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(O),str(R/'art/border_rider/candidates/shared_mount')]
import propagate as fit
import verify_rear_draw_r124 as protection
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
donor=json.loads((O/'riding_native_receipt.json').read_text());src=R/donor['candidate'];assert sha(src)==donor['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.scene.frame_set(1);before=protection.inventory()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];spear=bpy.data.objects['BR_Spear']
fingers={b.name:np.array(b.matrix_basis) for b in rig.pose.bones if b.name.startswith(('index_','middle_','ring_','pinky_','thumb_'))};assert len(fingers)==40
socket=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@spear.matrix_world
constraints={b.name:[(c.name,c.type,c.influence) for c in b.constraints] for b in rig.pose.bones}
lengths={(a,b):(rig.pose.bones[a].head-rig.pose.bones[b].head).length for a,b in [('upperarm_l','lowerarm_l'),('lowerarm_l','hand_l'),('upperarm_r','lowerarm_r'),('lowerarm_r','hand_r')]}
results=[]
for kind in ('relaxed','attentive'):
 rec=json.loads((O/('spear_'+kind+'_native_receipt.json')).read_text());src=R/rec['candidate'];assert sha(src)==rec['candidate_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];spear=bpy.data.objects['BR_Spear']
 assert before==protection.inventory(),'Saved mesh/UV/weights/material drift'
 assert constraints=={b.name:[(c.name,c.type,c.influence) for c in b.constraints] for b in rig.pose.bones}
 maximum=dict(fingers=0.,grip=0.,limb_m=0.,strap_endpoint_m=0.);count=0
 for f in np.arange(1,321.1,.5):
  sc.frame_set(int(f),subframe=float(f-int(f)));count+=1
  maximum['fingers']=max(maximum['fingers'],max(float(np.abs(np.array(rig.pose.bones[n].matrix_basis)-m).max()) for n,m in fingers.items()))
  maximum['grip']=max(maximum['grip'],float(np.abs(np.array(spear.matrix_world)-np.array((rig.matrix_world@rig.pose.bones['hand_r'].matrix)@socket)).max()))
  maximum['limb_m']=max(maximum['limb_m'],max(abs((rig.pose.bones[a].head-rig.pose.bones[b].head).length-length) for (a,b),length in lengths.items()))
  ct=fit.tree(bpy.data.objects['R136_Case']);tt=fit.tree(bpy.data.objects['BR_Tack'])
  for n in ('R136_Saddle_Strap_1','R136_Saddle_Strap_2'):
   p=fit.world(bpy.data.objects[n]);maximum['strap_endpoint_m']=max(maximum['strap_endpoint_m'],float(ct.find_nearest(p[-4:].mean(0))[3]),float(tt.find_nearest(p[:4].mean(0))[3]))
 assert maximum['fingers']<5e-6 and maximum['grip']<5e-6 and maximum['limb_m']<5e-6 and maximum['strap_endpoint_m']<.0005,maximum
 sc.frame_set(1);first={n:fit.world(bpy.data.objects[n]) for n in ('BR_Tack','BR_Spear','Kenchoo_Body_CC0_Gaits_PROOF','R136_Case')}
 sc.frame_set(321);seam=max(float(np.linalg.norm(fit.world(bpy.data.objects[n])-a,axis=1).max()) for n,a in first.items());assert seam<5e-6,seam
 results.append(dict(id='spear_'+kind,candidate_sha256=rec['candidate_sha256'],samples=count,maximum=maximum,loop_seam_m=seam,original_mesh_material_records_exact=True,original_constraints_exact=True,anatomy_scope='Original fixed lengths and fists plus reused full clip/ready arm; no universal human-motion proof'))
 print('## R136 saved idle audit',kind,maximum,seam,flush=True)
 (O/'native_idle_audit.json').write_text(json.dumps(dict(results=results,author_review='pending',installed=False),indent=2)+'\n')
