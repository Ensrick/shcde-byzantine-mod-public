"""Independent forearm axial rotation must not orbit the wrist joint."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;data=json.loads((ROOT/'targets_shoulder.json').read_text());samples=[]
for frame in [0,44]:
 scene.frame_set(frame);bpy.context.view_layer.update()
 for s,c in data['frames'][frame]['arms'].items():
  pb=rig.pose.bones[c['setup']['names']['Forearm']];saved=pb.matrix_basis.copy();points=[]
  for angle in [-60,0,60]:
   pb.rotation_euler=(0,math.radians(angle),0);bpy.context.view_layer.update();W=rig.pose.bones['hand_'+s].head.copy();E=rig.pose.bones['lowerarm_'+s].head.copy();axis=pb.matrix.col[1].to_3d().normalized()
   points.append({'angle_deg':angle,'wrist_rig':list(W),'wrist_axis_distance_mm':((W-E)-axis*(W-E).dot(axis)).length*1000,'forearm_head_vs_elbow_mm':(pb.head-E).length*1000})
  for pair in [(0,1),(1,2),(0,2)]:
   assert (Vector(points[pair[0]]['wrist_rig'])-Vector(points[pair[1]]['wrist_rig'])).length<.0001,('Forearm twist orbits the wrist',frame,s,points)
  samples.append({'frame':frame,'side':s,'points':points});pb.matrix_basis=saved;bpy.context.view_layer.update()
(ROOT/'twist_axis_regression.json').write_text(json.dumps({'scene_sha256':sha(bpy.data.filepath),'samples':samples,'scope':'native forearm twist-position invariance only'},indent=2));print('## Forearm axial position invariance passes',json.dumps(samples),flush=True)
