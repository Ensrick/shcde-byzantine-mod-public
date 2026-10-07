"""Ankle joint angles (foot vs shin, relative to rest, in the shin's frame): pitch (+ = toes up / dorsiflex), roll
(inversion/eversion) and twist about the shin, per frame. Args after --: label, first, last, step."""
import bpy,sys,json,math
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:];label=args[0];f0,f1,st=float(args[1]),float(args[2]),float(args[3])
scene=bpy.context.scene;rig=bpy.data.objects['Vanguard_R73_Original_Motion_Review_Rig']
def ankle(s):
    pc=rig.pose.bones['calf_'+s];pf=rig.pose.bones['foot_'+s];rc=rig.data.bones['calf_'+s];rf=rig.data.bones['foot_'+s]
    rel_p=pc.matrix.to_3x3().inverted()@pf.matrix.to_3x3();rel_r=rc.matrix_local.to_3x3().inverted()@rf.matrix_local.to_3x3()
    d=(rel_p@rel_r.inverted())   # foot rotation relative to its rest relation, in the shin's frame
    e=d.to_euler('XZY');return [round(math.degrees(a),1) for a in e]
rows=[];f=f0
while f<=f1+1e-6:
    scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();rows.append((f,ankle('l'),ankle('r')));f+=st
ext={s:[(min(r[1+i][j] for r in rows),max(r[1+i][j] for r in rows)) for j in range(3)] for i,s in enumerate('lr')}
print('## ankle angles',label,'xzy min/max l,r',json.dumps(ext),flush=True)
print('## ankle rows',label,json.dumps(rows[::max(1,len(rows)//16)]),flush=True)
