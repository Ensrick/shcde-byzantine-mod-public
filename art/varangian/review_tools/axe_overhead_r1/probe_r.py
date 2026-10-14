import bpy,json,sys,math
import numpy as np
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/axe_overhead_r1';b=json.loads((O/'build_receipt_r.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(O/b['candidate']),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];w=bpy.data.objects[b['weapon']];rows=[];last=None
for j in range(129):
 f=j/2;sc.frame_set(int(f),subframe=f%1);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();qs={p.name:p.matrix.to_quaternion() for p in rig.pose.bones};step=max(math.degrees(2*math.acos(min(1,abs(last[n].normalized().dot(q.normalized()))))) for n,q in qs.items()) if last else 0;last=qs;rows.append({'frame':f,'head':list(w.matrix_world@Vector((0,.20,.55))),'normal':list((w.matrix_world.to_3x3()@Vector((1,0,0))).normalized()),'step':step})
delivery=[]
for j,r in enumerate(rows[1:-1],1):
 v=(np.array(rows[j+1]['head'])-np.array(rows[j-1]['head']))*30;speed=float(np.linalg.norm(v));fraction=abs(float(v@np.array(r['normal'])))/max(.1,speed)
 if 26<=r['frame']<=36:delivery.append({'frame':r['frame'],'speed':speed,'fraction':fraction})
(O/'probe_r.json').write_text(json.dumps({'rows':rows,'maximum_step':max(r['step'] for r in rows),'delivery':delivery},indent=2)+'\n');print('PLANAR_R_ACTUAL',max(r['step'] for r in rows),delivery,flush=True)
