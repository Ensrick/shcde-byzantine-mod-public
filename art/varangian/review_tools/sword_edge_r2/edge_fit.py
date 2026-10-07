"""Measure actual blade plane against its evaluated cutting trajectory."""
import bpy,json,math,hashlib,sys
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_edge_r2'
SOURCE=ROOT/'art/varangian/review/sword_overhead_r1/Varangian_Sword_Overhead_R1.blend'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
base=json.loads((ROOT/'art/varangian/review_tools/sword_overhead_r1/manifest.json').read_text())
assert sha(SOURCE)==base['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];sc.frame_set(25);bpy.context.view_layer.update()
points=np.array([v.co[:] for v in weapon.data.vertices]);mean=points.mean(axis=0)
_,axes=np.linalg.eigh(np.cov(points.T));axis=Vector(axes[:,-1]);proj=(points-mean)@np.array(axis)
hand=weapon.matrix_world.inverted()@(rig.matrix_world@rig.pose.bones['hand_r'].head)
ends=[Vector(mean)+axis*float(proj.min()),Vector(mean)+axis*float(proj.max())]
if (ends[1]-hand).length<(ends[0]-hand).length:axis.negate();proj=-proj
blade=points[proj>float(proj.min())+.55*(float(proj.max())-float(proj.min()))]
_,blade_axes=np.linalg.eigh(np.cov(blade.T));normal=Vector(blade_axes[:,0]);normal=(normal-axis*normal.dot(axis)).normalized()
edge=axis.cross(normal).normalized();tip=Vector(mean)+axis*float(proj.max())
grip=Vector(mean)+axis*float((hand-Vector(mean)).dot(axis))
mount=Matrix(base['mounts'][weapon.name]);old_action=weapon.animation_data.action
def evaluate(t):
 sc.frame_set(math.floor(t),subframe=t%1);bpy.context.view_layer.update();return weapon.matrix_world.copy()
rows=[]
for t in np.arange(45,62.01,.5):
 before=evaluate(float(t-.125));after=evaluate(float(t+.125));m=evaluate(float(t));a=(m.to_3x3()@axis).normalized()
 velocity=(after@tip-before@tip)/(.25/30);perp=velocity-a*velocity.dot(a)
 if perp.length<.04 or velocity.z>=-.02:continue
 wanted=a.cross(perp).normalized();local=m.to_3x3().inverted()@wanted;local=(local-axis*local.dot(axis)).normalized()
 angle=math.atan2(axis.dot(normal.cross(local)),normal.dot(local));angle=(angle+math.pi/2)%math.pi-math.pi/2
 rows.append({'frame':float(t),'angle_rad':angle,'weight':perp.length,'tip_velocity_m_s':list(velocity)})
assert len(rows)>5
roll=.5*math.atan2(sum(r['weight']*math.sin(2*r['angle_rad']) for r in rows),sum(r['weight']*math.cos(2*r['angle_rad']) for r in rows))
def error(a):return abs((a+math.pi/2)%math.pi-math.pi/2)
report={'source_sha256':sha(SOURCE),'axis_local':list(axis),'blade_face_normal_local':list(normal),'blade_edge_axis_local':list(edge),'tip_local':list(tip),'grip_axis_pivot_local':list(grip),
 'constant_axial_roll_deg':math.degrees(roll),'samples':rows,'before_weighted_error_deg':math.degrees(sum(r['weight']*error(r['angle_rad']) for r in rows)/sum(r['weight'] for r in rows)),
 'after_weighted_error_deg':math.degrees(sum(r['weight']*error(r['angle_rad']-roll) for r in rows)/sum(r['weight'] for r in rows)),
 'limits':['Blade-plane alignment measured during descending cutting phase, not preparation/recovery.','Constant mounting roll; no independently flailing sword or wrist deformation.']}
(OUT/'edge_fit.json').write_text(json.dumps(report,indent=2));print('EDGE_FIT',json.dumps({k:v for k,v in report.items() if k!='samples'}),flush=True)
if 'build' not in sys.argv:sys.exit(0)
correction=Matrix.Translation(grip)@Matrix.Rotation(roll,4,axis)@Matrix.Translation(-grip)
weapon.animation_data_clear();weapon.rotation_mode='QUATERNION';prev=None;max_pivot=0.;states=[]
for i in range(145):
 t=1+i*.5;sc.frame_set(math.floor(t),subframe=t%1);bpy.context.view_layer.update()
 hand_world=rig.matrix_world@rig.pose.bones['hand_r'].matrix;original=hand_world@mount;world=original@correction
 max_pivot=max(max_pivot,(world@grip-original@grip).length)
 local=turn.matrix_world.inverted()@world;l,q,s=local.decompose();q.make_compatible(prev or q);prev=q.copy()
 weapon.location=l;weapon.rotation_quaternion=q;weapon.scale=s
 for p in ('location','rotation_quaternion','scale'):weapon.keyframe_insert(p,frame=t)
for fc in weapon.animation_data.action.fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
weapon.animation_data.action.name='Varangian_Sword_Edge_Aligned_R2'
sc.frame_set(25);bpy.context.preferences.filepaths.save_version=0
candidate=OUT/'Varangian_Sword_Overhead_Edge_R2.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
base.update({'state':'PROPOSED','author_review':'pending','candidate':candidate.name,'candidate_sha256':sha(candidate),
 'source_r1':SOURCE.relative_to(ROOT).as_posix(),'source_r1_sha256':sha(SOURCE),'edge_roll_deg':math.degrees(roll),'grip_axis_pivot_error_m':max_pivot,
 'allowed_changes':'Sword axial mounting roll only; body, fingers, shield, materials and existing baked cloak unchanged.',
 'cloth':'R1 frozen native cloth retained; body motion unchanged. New sword/cloth contact still needs review.'})
base['mounts'][weapon.name]=[list(r) for r in mount@correction]
(OUT/'manifest.json').write_text(json.dumps(base,indent=2));print('EDGE_CANDIDATE_READY',base['candidate_sha256'],flush=True)
