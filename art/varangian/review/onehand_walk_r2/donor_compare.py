"""Agent diagnostic: knee flexion, knee track, pelvis height, step length and toe bend of candidate walk donors,
retargeted rest-aware onto a disposable proxy of the shared rig (the same transfer the walk fit uses)."""
import bpy,json,sys,math
from pathlib import Path
import numpy as np
from mathutils import Matrix
args=sys.argv[sys.argv.index('--')+1:];ART=Path(args[0]);out=Path(args[1]);sys.path.insert(0,str(ART/'tools'));import anim_cookbook as ac
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(ART/'varangian/Varangian_Core.blend'),link=False) as (src,dst):dst.objects=['Shared_Humanoid_CC0_Rig']
proxy=dst.objects[0];bpy.context.collection.objects.link(proxy);proxy.parent=None;proxy.matrix_world=Matrix.Identity(4);proxy.animation_data_clear()
for p in proxy.pose.bones:
 for c in list(p.constraints):p.constraints.remove(c)
 p.matrix_basis=Matrix.Identity(4)
bind_ball={s:math.degrees(proxy.data.bones['foot_'+s].matrix_local.to_3x3().col[1].angle(proxy.data.bones['ball_'+s].matrix_local.to_3x3().col[1])) for s in 'lr'}
res=dict(bind_foot_to_ball_deg=bind_ball,clips={})
for lib,glb,clips in [('ual1','UAL1_Standard.glb',['Walk_Loop','Walk_Formal_Loop']),('ual2','UAL2_Standard.glb',['Walk_Carry_Loop'])]:
 known=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ART/'shared_humanoid/assets'/glb));srcrig=next(o for o in bpy.data.objects if o not in known and o.type=='ARMATURE')
 for name in clips:
  a=bpy.data.actions[name];ac.play(srcrig,a);f0,f1=[int(round(v)) for v in a.frame_range];rt=ac.retarget_action(srcrig,proxy,list(range(f0,f1+1)),'cmp_'+name);ac.play(proxy,rt);rows=[]
  for f in range(f0,f1+1):
   bpy.context.scene.frame_set(f);bpy.context.view_layer.update();m={n:np.array(proxy.pose.bones[n].matrix) for n in ['pelvis','thigh_l','calf_l','foot_l','ball_l','thigh_r','calf_r','foot_r','ball_r']};r=dict(frame=f,pelvis_z=float(m['pelvis'][2,3]))
   for s in 'lr':
    h,k,a_=m['thigh_'+s][:3,3],m['calf_'+s][:3,3],m['foot_'+s][:3,3];u=k-h;v=a_-k;flex=math.degrees(math.acos(np.clip(u@v/np.linalg.norm(u)/np.linalg.norm(v),-1,1)))
    line=a_-h;t=(k-h)@line/(line@line);off=k-(h+t*line);fwd=m['foot_'+s][:3,1];fwd=fwd-line*(fwd@line)/(line@line);fwd/=np.linalg.norm(fwd);side=np.cross(line/np.linalg.norm(line),fwd)
    toe=math.degrees(math.acos(np.clip(m['foot_'+s][:3,1]@m['ball_'+s][:3,1],-1,1)))
    r[s]=dict(knee_flex=flex,knee_off_line_m=float(np.linalg.norm(off)),knee_sideways_m=float(off@side),ankle=a_.tolist(),foot_to_ball_deg=toe)
   rows.append(r)
  fl=[r['l']['knee_flex'] for r in rows];pz=[r['pelvis_z'] for r in rows];ay=[r['l']['ankle'][1] for r in rows]
  res['clips'][name]=dict(frames=[f0,f1],seconds=(f1-f0)/30,knee_l_range=[min(fl),max(fl)],pelvis_z_range=[min(pz),max(pz)],ankle_l_y_range=[min(ay),max(ay)],knee_sideways_l_range=[min(r['l']['knee_sideways_m'] for r in rows),max(r['l']['knee_sideways_m'] for r in rows)],toe_l_range=[min(r['l']['foot_to_ball_deg'] for r in rows),max(r['l']['foot_to_ball_deg'] for r in rows)],rows=rows)
  print('DONOR',name,json.dumps({k:v for k,v in res['clips'][name].items() if k!='rows'}),flush=True)
json.dump(res,open(out,'w'),indent=1);print('BIND',bind_ball)
