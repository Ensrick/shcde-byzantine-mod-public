"""Read-only pop detector for a looping walk (template: danish_forward_death_r4/pop_detect.py).
Per-frame world step of key bones, props and cloak vertices against the surrounding nine frames, with the loop
wrapped (frame 59 -> 60 = 0 -> 1), so a seam jump or a one-frame snap stands out from ordinary fast motion."""
import bpy,sys,json,math
import numpy as np
args=sys.argv[sys.argv.index('--')+1:];path=args[0];out=args[1];props=args[2].split(';');cloaks=[c for c in args[3].split(';') if c] if len(args)>3 else []
bpy.ops.wm.open_mainfile(filepath=path);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
B=['pelvis','spine_03','Head','hand_r','hand_l','foot_l','foot_r','lowerarm_r','lowerarm_l','calf_l','calf_r','ball_l','ball_r']
pos={k:[] for k in B+props+cloaks};rot={k:[] for k in B+props}
F=list(range(0,61))
for f in F:
 sc.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
 for b in B:m=rig.matrix_world@rig.pose.bones[b].matrix;pos[b].append(np.array(m.translation));rot[b].append(m.to_quaternion())
 for p in props:m=bpy.data.objects[p].evaluated_get(dg).matrix_world;pos[p].append(np.array(m.translation));rot[p].append(m.to_quaternion())
 for c in cloaks:
  ev=bpy.data.objects[c].evaluated_get(dg);me=ev.to_mesh();co=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',co);ev.to_mesh_clear();pos[c].append(co.reshape(-1,3))
n=60;rows=[];series={}
seam_pos={k:float(np.abs(np.array(pos[k][60])-np.array(pos[k][0])).max()) for k in pos}
for k in B+props+cloaks:
 if k in cloaks:d=[float(np.linalg.norm(pos[k][(i+1)%n]-pos[k][i],axis=1).max()) for i in range(n)];a=[0.]*n
 else:
  d=[float(np.linalg.norm(pos[k][(i+1)%n]-pos[k][i])) for i in range(n)]
  a=[min(x,360-x) for x in (math.degrees(rot[k][i].rotation_difference(rot[k][(i+1)%n]).angle) for i in range(n))]
 series[k]=dict(step_m=d,step_deg=a)
 for i in range(n):
  ctx=[d[j%n] for j in range(i-4,i+5) if j!=i];med=float(np.median(ctx))+.002
  actx=[a[j%n] for j in range(i-4,i+5) if j!=i];amed=float(np.median(actx))+.5
  rows.append(dict(part=k,frame=i,step_mm=round(d[i]*1000,1),ratio=round(d[i]/med,2),step_deg=round(a[i],2),deg_ratio=round(a[i]/amed,2)))
top=sorted(rows,key=lambda r:-(max(r['ratio'],r['deg_ratio'])))[:16]
json.dump(dict(scene=path,frames='0-59 wrapped (60 = 0)',seam_frame60_minus_frame0_max_m=seam_pos,top=top,series=series),open(out,'w'),indent=1)
for r in top:print('POP',r,flush=True)
print('SEAM',max(seam_pos.values()),flush=True)
