"""R2 boot calibration on the approved rest (read-only): sole regions in the foot frame with the toe joint at its
bind angle, bind-pose sole flatness, and the boot's heel-to-toe direction in the foot frame (for an even toe-out)."""
import bpy,json,sys,hashlib
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).absolute().parent;REV=Path(sys.argv[sys.argv.index('--')+1]);ART=REV.parents[1];REPO=ART.parent
sys.path.insert(0,str(ART/'tools'));import anim_cookbook as ac
R1=REV/'onehand_walk_r1';cal=json.loads((R1/'calibration.json').read_text());S=cal['scenes']['sword'];path=REPO/S['path']
assert hashlib.sha256(path.read_bytes()).hexdigest()==S['sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
soles=json.loads((REV/'danish_straight_legs_r5/sole_regions.json').read_text());bg=bpy.data.objects['Varangian_Armour_BG'];out={}
def measure(label):
 bpy.context.view_layer.update();v=ac.world_mesh(bg)[0];res={}
 for s,reg in soles.items():
  fm=rig.matrix_world@rig.pose.bones['foot_'+s].matrix;inv=np.array(fm.inverted())
  loc={p:(np.c_[v[reg[p+'_ids']],np.ones(len(reg[p+'_ids']))]@inv.T)[:,:3] for p in ['toe','heel','all']}
  heel_c=loc['heel'].mean(0);toe_c=loc['toe'].mean(0)
  res[s]=dict(heel_min_z=float(v[reg['heel_ids'],2].min()),toe_min_z=float(v[reg['toe_ids'],2].min()),sole_local={p:loc[p].tolist() for p in loc},heel_to_toe_local=(toe_c-heel_c).tolist(),
   heel_to_toe_world=list((np.array(fm.to_3x3())@(toe_c-heel_c))),foot_world=[list(r) for r in fm],ball_to_foot_deg=float(np.degrees(np.arccos(np.clip(np.array(rig.pose.bones['foot_'+s].matrix.to_3x3().col[1])@np.array(rig.pose.bones['ball_'+s].matrix.to_3x3().col[1]),-1,1)))))
 out[label]=res;print('BOOTS',label,{s:(round(r['heel_min_z']*1000,1),round(r['toe_min_z']*1000,1),round(r['ball_to_foot_deg'],2)) for s,r in res.items()},flush=True)
sc.frame_set(1);measure('approved_rest')
for s in 'lr':rig.pose.bones['ball_'+s].matrix_basis=Matrix.Identity(4)
measure('approved_rest_ball_at_bind')
rig.animation_data_clear()
for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
measure('bind')
(H/'boot_calibration.json').write_text(json.dumps(dict(source=S['path'],source_sha256=S['sha256'],states=out)));print('BOOT_CALIBRATION_DONE',flush=True)
