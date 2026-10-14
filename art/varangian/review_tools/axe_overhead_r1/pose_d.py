"""Inspect independent feasible raised-arm solutions and existing fitting key."""
import bpy,json,sys,math
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';sys.path[:0]=[str(H),str(R/'art/varangian/review_tools/axe_combat_idle_r1')]
import migrate_c,arm_fk_b as fk,geometry,arm_controls as arm
x=json.loads((O/'inventory.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(R/x['source']),load_ui=False);bpy.context.scene.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rig.animation_data.action=None;p=migrate_c.install(rig,x['profile']);model=fk.Arm(rig,p,Matrix(x['props'][x['axe']['weapon_name']]['mount']));start=model.start();shoulder=model.fk(start)['UpperDriver'][:3,3];out=np.array((rig.pose.bones['clavicle_r'].head-rig.pose.bones['clavicle_l'].head).normalized());rng=np.random.default_rng(178);records=[];torso=bpy.data.objects['Varangian_Armour_Torso'];key=next(k for k in torso.data.shape_keys.key_blocks if k.name!='Basis');original=key.value
for label,delta,edelta,axis in [('prime',[-.10,.03,.35],[-.13,-.06,.19],[0,.98,.20]),('delivery',[-.10,-.42,.07],[-.12,-.21,.01],[0,-.45,.89]),('follow',[-.11,-.40,-.25],[-.13,-.20,-.15],[0,-.96,.28])]:
 wrist=shoulder+np.array(delta);elbow=shoulder+np.array(edelta);axis=np.array(axis);axis/=np.linalg.norm(axis)
 def res(q):
  m=model.fk(q);e=m['LowerDriver'][:3,3];outward=(e-shoulder)@out
  return np.r_[350*(m['HandDriver'][:3,3]-wrist),180*(e-elbow),35*(m['weapon'][:3,2]-axis),5000*max(0.,.055-outward)]
 seeds=[start]+[rng.uniform(model.lo,model.hi) for _ in range(500)];seeds=sorted(seeds,key=lambda q:res(q)@res(q))[:15];solutions=[model.fit(res,q,250) for q in seeds];solutions=sorted(solutions,key=lambda z:z[1]);rows=[]
 for q,cost in solutions[:6]:
  arm.set_request(rig,p,model.values(q));ks=[]
  for v in [1.,.5,0.]:
   key.value=v;bpy.context.view_layer.update();g=geometry.elbow_report(rig);ks.append({'value':v,'geometry':g})
  rows.append({'values':model.values(q),'cost':cost,'actual':arm.observe(rig,p),'axis':list(model.fk(q)['weapon'][:3,2]),'key_tests':ks})
 key.value=original;records.append({'phase':label,'wrist_target':list(wrist),'elbow_target':list(elbow),'solutions':rows});print('INDEPENDENT_POSE',label,rows[0]['values'],rows[0]['cost'],flush=True)
(O/'pose_d.json').write_text(json.dumps({'state':'NATIVE_FEASIBILITY_DIAGNOSTIC','key':key.name,'records':records,'scene_saved':False},indent=2)+'\n')
