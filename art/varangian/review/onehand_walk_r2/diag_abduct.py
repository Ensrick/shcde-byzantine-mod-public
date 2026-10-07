"""Agent diagnostic: weapon/leg crossings if the whole weapon arm were abducted about the shoulder by extra angles."""
import bpy,sys,json,math
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
args=sys.argv[sys.argv.index('--')+1:];scene=args[0];prop=args[1];out=Path(args[2]);ART=Path(args[3]);angles=[float(a) for a in args[4].split(',')];swing=[float(a) for a in args[5].split(',')];wrist=[float(a) for a in args[6].split(',')];wrist_fwd=[float(a) for a in args[7].split(',')];humeral=[float(a) for a in args[8].split(',')] if len(args)>8 else [0.]
sys.path.insert(0,str(ART/'tools'));import anim_cookbook as ac
bpy.ops.wm.open_mainfile(filepath=scene);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
res={}
for f in range(0,60,2):
 sc.frame_set(f);bpy.context.view_layer.update()
 pco,ptri=ac.world_mesh(bpy.data.objects[prop]);shoulder=np.array((rig.matrix_world@rig.pose.bones['upperarm_r'].matrix).translation)
 chest=np.array((rig.matrix_world@rig.pose.bones['spine_03'].matrix).to_3x3());fwd=-chest[:,2] if False else None
 lat=np.array((rig.matrix_world@rig.pose.bones['upperarm_l'].matrix).translation)-shoulder;lat/=np.linalg.norm(lat);up=np.array([0,0,1.]);fwd=np.cross(up,lat);fwd/=np.linalg.norm(fwd)
 trees=[]
 for n in ['Varangian_Armour_BG','Varangian_Armour_Torso']:
  bco,btri=ac.world_mesh(bpy.data.objects[n]);trees.append(BVHTree.FromPolygons([tuple(v) for v in bco],[tuple(int(i) for i in x) for x in btri]))
 hand=np.array((rig.matrix_world@rig.pose.bones['hand_r'].matrix).translation);elbow=np.array((rig.matrix_world@rig.pose.bones['lowerarm_r'].matrix).translation);far=np.linalg.norm(pco-hand,axis=1)>.15
 for a in angles:
  for s in swing:
   for w in wrist:
    for wf in wrist_fwd:
     for hu in humeral:
      R=np.array(Matrix.Rotation(math.radians(a),3,Vector(fwd)))@np.array(Matrix.Rotation(math.radians(-s),3,Vector(lat)))@np.array(Matrix.Rotation(math.radians(hu),3,Vector(elbow-shoulder)))
      co=(pco-shoulder)@R.T+shoulder;h2=(hand-shoulder)@R.T+shoulder;W=np.array(Matrix.Rotation(math.radians(w),3,Vector(fwd)))@np.array(Matrix.Rotation(math.radians(-wf),3,Vector(lat)));co=(co-h2)@W.T+h2
      pt=BVHTree.FromPolygons([tuple(v) for v in co],[tuple(int(i) for i in x) for x in ptri])
      near=np.linalg.norm(co[ptri].mean(1)-h2,axis=1)<.15;allp=[pp for t in trees for pp in pt.overlap(t)];npairs=sum(1 for a_,b_ in allp if near[a_]);pairs=len(allp)-npairs;dmin=min(min((t.find_nearest(Vector(v))[3] for v in co[far][::7]),default=9) for t in trees)
      k=f'shoulder_abd{a}|swing{s}|wrist_out{w}|wrist_fwd{wf}|humeral{hu}';res.setdefault(k,[]).append(dict(frame=f,pairs=pairs,hilt_pairs=npairs,min_distance_m=float(dmin)))
for k,v in res.items():print('ABDUCT',k,'max_pairs',max(r['pairs'] for r in v),'frames_crossing',sum(r['pairs']>0 for r in v),'hilt_pairs_max',max(r['hilt_pairs'] for r in v),'min_dist_mm',round(min(r['min_distance_m'] for r in v)*1000,1),flush=True)
json.dump(res,open(out,'w'),indent=1)
