"""Read actual native socket and bounded arm FK; upright rest fit, offline only."""
import sys,json,math,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(O))
sys.path.insert(0,str(R/'art/border_rider/candidates/shared_mount'))
import victory_r52 as salute
import arm as newarm
jab=salute.jab
rec=json.loads((R/'art/border_rider/review/equipment_idle_r136/spear_relaxed_native_receipt.json').read_text())
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==rec['candidate_sha256']
sc=bpy.context.scene;sc.frame_set(1)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];spear=bpy.data.objects['BR_Spear']
socket=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@spear.matrix_world
print('## ACTUAL socket',list(map(list,socket)),'old',list(map(list,salute.SOCKET)),flush=True)
rig.animation_data.action=None
arm=newarm.Arm(rig,salute.SETUP,salute.SOCKET,salute.CAL)
seed=jab.controls_vector(rig,salute.SETUP)
parent=jab.build.matrices(rig,[arm.parent])[arm.parent]
m,p,d,palm=arm.features(seed,parent)
print('## source controls',seed.tolist(),'grip',list(p),'shaft',list(d),'palm',list(palm),flush=True)
print('## actual native hand versus FK',float(np.abs(np.array(m['hand_r'])-np.array(rig.pose.bones['hand_r'].matrix)).max()),flush=True)
arm.lo[5:]=(-26,-12);arm.hi[5:]=(26,12)
print('## quivers',[(o.name,o.hide_render) for o in bpy.data.objects if 'quiver' in o.name.lower()],flush=True)
rows=[]
for label,target in [('clear_late',(-.50,-.84,1.95))]:
 x,metrics=arm.solve_salute(target,(0,-.28,.96),parent,seed,Vector((-1,0,0)))
 arm.apply(x)
 actual=rig.matrix_world@rig.pose.bones['hand_r'].matrix@salute.SOCKET
 metrics['actual_grip']=list(actual.translation);metrics['actual_shaft']=list(actual.to_3x3().col[2].normalized())
 print('## target',label,json.dumps(metrics),flush=True)
 print('## quiver bounds',tuple(min(v.co[k] for v in bpy.data.objects['BR_Quiver'].evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices) for k in range(3)),flush=True)
 rows.append(dict(label=label,target=target,controls=x.tolist(),metrics=metrics))
 jab.base.rs.setup_render(jab.base.CFG,8);jab.base.rs.setup_lights(jab.base.CFG,jab.base.CFG['lighting']['preset'])
 cam=jab.base.hc.gk.ensure_camera('R137_Probe')
 for view,dir in [('quarter',(1,1,-.12)),('front',(0,1,-.12)),('side',(1,0,-.12))]:
  jab.base.hc.gk.aim_camera(cam,Vector((0,-.25,1.90)),Vector(dir),4.8)
  dest=O/'_work/probe'/f'{label}_{view}.png';dest.parent.mkdir(parents=True,exist_ok=True)
  jab.base.hc.gk.render_png(cam,dest,(560,560))
(O/'clear_late_probe_receipt.json').write_text(json.dumps(dict(source=rec['candidate'],source_sha256=rec['candidate_sha256'],native_controls=seed.tolist(),socket_actual=list(map(list,socket)),keys=rows),indent=2)+'\n')
