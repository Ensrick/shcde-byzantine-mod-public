"""Read-only Lord strike metrics per frame (Claude, 2026-10-05).

Body frame from the rig: out = left shoulder - right shoulder, up = pelvis -> head,
forward = out x up. Elbow lateral is the elbow's offset from its own shoulder along
that side's outward direction (positive = flared out). Mace pitch is the haft
direction above (+) or below (-) horizontal, pointing to the head end.
Prints JSON rows; argv[-1] = 'start:end:step' in scene frames.
"""
import bpy,json,math,sys
import numpy as np
from mathutils import Vector
scene=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];mace=bpy.data.objects['Lord_Drawn_Spathion']
a,b,c=(int(x) for x in sys.argv[-1].split(':'))
loc=np.array([list(v.co) for v in mace.data.vertices]);zlo,zhi=loc[:,2].min(),loc[:,2].max()
W=lambda n:rig.matrix_world@rig.pose.bones[n].head
rows=[]
for f in range(a,b+1,c):
 scene.frame_set(f);bpy.context.view_layer.update()
 out=(W('upperarm_l')-W('upperarm_r')).normalized();up=(W('Head')-W('pelvis')).normalized();fwd=out.cross(up).normalized()
 mid=(W('upperarm_l')+W('upperarm_r'))/2;pel=W('pelvis')
 r=dict(frame=f)
 for s,side in (('l',out),('r',-out)):
  sh=W('upperarm_'+s);el=W('lowerarm_'+s);wr=W('hand_'+s)
  r['elbow_lat_'+s]=round((el-sh).dot(side)*100,1)
  r['elbow_fwd_'+s]=round((el-sh).dot(fwd)*100,1)
  r['hand_lat_'+s]=round((wr-mid).dot(side)*100,1)
 hm=(W('hand_l')+W('hand_r'))/2
 r['hands_up_from_pelvis']=round((hm-pel).dot(up)*100,1);r['hands_fwd']=round((hm-mid).dot(fwd)*100,1)
 M=mace.matrix_world;h=M@Vector((0,0,zhi));g=M@Vector((0,0,zlo));ax=(h-g).normalized()
 r['mace_pitch']=round(math.degrees(math.asin(max(-1,min(1,ax.z)))),1);r['head_z']=round(h.z*100,1)
 # Sideways lean of the haft: its component along the body's left-right axis
 # (positive = toward his left), and the hand midpoint's offset from the chest centre.
 r['mace_side_deg']=round(math.degrees(math.asin(max(-1,min(1,ax.dot(out))))),1)
 r['hands_centre_cm']=round((hm-W('spine_03')).dot(out)*100,1)
 r['spine_bend']=round(math.degrees(up.angle(Vector((0,0,1)))),1)
 rows.append(r)
print('## rows '+json.dumps(rows),flush=True)
