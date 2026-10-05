"""Elbow-down shield carry checkpoint. R87 gait is not rebuilt until pose review."""
import bpy, json, sys, math
from pathlib import Path
from mathutils import Matrix, Vector
HERE=Path(__file__).resolve().parent; REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'))
import common as h
m=json.loads((HERE.parent/'walk_r87/manifest.json').read_text())
assert h.sha(bpy.data.filepath)==m['sha256']
rig=bpy.data.objects[m['rig']]; ps=rig.pose.bones; scene=bpy.context.scene
h.c.ac.play(rig,bpy.data.actions[m['action']]); scene.frame_set(1); bpy.context.view_layer.update()
base={n:p.matrix.copy() for n,p in ps.items()}
localbase={n:p.matrix_basis.copy() for n,p in ps.items()}
S,E,W=[ps[n].head.copy() for n in ('upperarm_l','lowerarm_l','hand_l')]
oldlo=ps['lowerarm_l'].matrix.to_3x3().normalized()
oldhand=ps['hand_l'].matrix.to_3x3().normalized()
body=(ps['spine_03'].matrix@ps['spine_03'].bone.matrix_local.inverted()).to_quaternion()
# Specify hand location AND an elbow below the shoulder. A small hand offset
# with the old elbow pole keeps the old horizontal upper-arm relationship.
a=(E-S).length; b=(W-E).length
# Preserve the already fitted forearm/grasp direction. This keeps the shield
# upright instead of rotating the long shield with a newly forward-pointing
# forearm. Lower the elbow through the upper-arm relationship first.
desired_elbow=S+body@(Vector((.25,-.88,-.40)).normalized()*a)
target=desired_elbow+(W-E)
reach=target-S; d=reach.length; axis=reach.normalized()
assert abs(a-b)<d<a+b
along=(a*a-b*b+d*d)/(2*d); center=S+axis*along
pole=desired_elbow-center; pole-=axis*pole.dot(axis)
elbow=center+pole.normalized()*math.sqrt(a*a-along*along)
up=(elbow-S).normalized(); fore=(target-elbow).normalized(); hinge=up.cross(fore).normalized()
def frame(y,z):
 y=y.normalized(); z=(z-y*z.dot(y)).normalized()
 return Matrix((y,z,y.cross(z))).transposed()
bu=rig.data.bones['upperarm_l'].matrix_local.to_3x3().normalized()
bl=rig.data.bones['lowerarm_l'].matrix_local.to_3x3().normalized()
bh=bu.col[1].cross(bl.col[1]).normalized()
ru=frame(up,hinge)@frame(bu.col[1],bh).transposed()@bu
rl=frame(fore,hinge)@frame(bl.col[1],bh).transposed()@bl
# Forearm pronation: keep the shield's facing normal as close as possible to
# its original front-facing direction. Rotate the whole forearm, not the wrist
# or shield socket. The elbow remains a hinge; no bone stretches or mesh edits.
normal=body@Vector((0,-1,0)); localnormal=oldlo.inverted()@normal
candidate=rl@localnormal
v=candidate-fore*candidate.dot(fore); goal=normal-fore*normal.dot(fore)
twist=math.atan2(fore.dot(v.cross(goal)),v.dot(goal))
assert abs(math.degrees(twist))<85,('Excess forearm pronation',math.degrees(twist))
rl=Matrix.Rotation(twist,3,fore)@rl
rig.animation_data_clear()
for n,rot,pos in [('upperarm_l',ru,S),('lowerarm_l',rl,elbow),('hand_l',rl@oldlo.inverted()@oldhand,target)]:
 ps[n].matrix=Matrix.Translation(pos)@rot.to_4x4(); bpy.context.view_layer.update()
hand=ps['hand_l']; wrist=hand.head.copy()
actualfore=(wrist-ps['lowerarm_l'].head).normalized()
knuckle=(ps['middle_01_l'].head-wrist).normalized()
hand.matrix=Matrix.Translation(wrist)@(knuckle.rotation_difference(actualfore).to_matrix()@hand.matrix.to_3x3().normalized()).to_4x4()
bpy.context.view_layer.update()
assert (ps['lowerarm_l'].head-elbow).length<2e-5
assert (ps['hand_l'].head-target).length<2e-5
unchanged=max(max(abs(x-y) for ra,rb in zip(p.matrix,base[n]) for x,y in zip(ra,rb)) for n,p in ps.items() if n not in {'upperarm_l','lowerarm_l','hand_l'} and not n.endswith('_l') )
localerror=max(max(abs(x-y) for ra,rb in zip(p.matrix_basis,localbase[n]) for x,y in zip(ra,rb)) for n,p in ps.items() if n not in {'upperarm_l','lowerarm_l','hand_l'})
assert localerror<1e-5,('Unrelated local pose changed',localerror)
keys={}
for n,p in ps.items():
 for prop in ('rotation_quaternion','location','scale'):
  for j,v in enumerate(getattr(p,prop)):keys[(f'pose.bones["{n}"].{prop}',j)]=[1,float(v)]
action=h.c.ac.write_keys('Vanguard_R89_Elbow_Down_Shield_Pose',rig,keys); h.c.ac.play(rig,action)
scene.frame_start=1; scene.frame_end=1
out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-walk-r89'); out.mkdir(parents=True,exist_ok=True)
dest=out/'vanguard_elbow_down_pose_r89.blend'; bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
new={k:v for k,v in m.items() if k not in ('construction_rows','preview_gifs')}
new.update(scene=str(dest),sha256=h.sha(dest),source_scene=m['scene'],source_sha256=m['sha256'],action=action.name,raw_render_root=str(out),status='Elbow-down pose checkpoint; static geometry and author review pending',author_review='pending',scope='Static left-arm checkpoint on R87 frame 1. Original equipment mounts, wrist/fingers, appearance, legs and sword arm preserved; no new walk bake or game export.',pose_metrics={'old_points':[list(x) for x in (S,E,W)],'new_points':[list(ps[n].head) for n in ('upperarm_l','lowerarm_l','hand_l')],'upper_arm_from_down_deg':math.degrees(up.angle(body@Vector((0,0,-1)))),'forearm_pronation_deg':math.degrees(twist),'elbow_flexion_deg':math.degrees(up.angle(fore)),'unrelated_matrix_max_error':unchanged},preview_stills=[])
(HERE/'manifest.json').write_text(json.dumps(new,indent=2)+'\n')
print('## R89 elbow-down pose',new['pose_metrics'],flush=True)
