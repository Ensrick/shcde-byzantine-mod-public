"""Separate complete B4 correction: forward knee plane and torso-fixed back shield."""
import bpy,sys,json,math,hashlib,copy
from pathlib import Path
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(HERE.parent),str(REPO/'art/hoplite/sprites'),str(REPO/'runtime/preview/tools')];sys.dont_write_bytecode=True
import b1_common as b1,b2_common as b2,b3_common,render_sprites as rs
from render_hoplite_b3 import patch_renderer
patch_renderer(rs,b1,b2)
ctx=b1.Ctx();ctx.detach();ctx.turntable.rotation_euler.z=0;b2.attach_spear_to_palm(ctx)
cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text())
poses,meta,full=rs.load_block(cfg,'dig_private');extra=rs.DigExtras(ctx,full,poses)
original=copy.deepcopy(poses);out=HERE/'out';out.mkdir(exist_ok=True)

def align_leg(name,head,tail):
 # The original rest X axis defines the knee hinge; choose its world hemisphere
 # consistently, rather than rotating a backwards leg through a 180-degree roll.
 rest=ctx.rig.data.bones[name].matrix_local.to_3x3();y=(tail-head).normalized()
 x=rest.col[0]-y*rest.col[0].dot(y);x.normalize();z=x.cross(y).normalized()
 ctx.rig.pose.bones[name].matrix=Matrix.Translation(head)@Matrix((x,y,z)).transposed().to_4x4()
 bpy.context.view_layer.update()

def forward_leg(pose,side):
 b1.apply_pose(ctx,pose);rig=ctx.rig;mw=rig.matrix_world
 th,ca,fo=[rig.pose.bones[n+'_'+side] for n in ('thigh','calf','foot')]
 hip,knee,ankle=th.head.copy(),ca.head.copy(),fo.head.copy();foot=fo.matrix.copy()
 a,b=(knee-hip).length,(ankle-knee).length;axis=ankle-hip;d=axis.length;axis.normalize()
 forward=mw.inverted().to_3x3()@b2.FRONT
 pole=(forward-axis*forward.dot(axis)).normalized();along=(a*a+d*d-b*b)/(2*d)
 newknee=hip+axis*along+pole*math.sqrt(max(0,a*a-along*along))
 align_leg(th.name,hip,newknee);align_leg(ca.name,newknee,ankle)
 fo.matrix=foot;bpy.context.view_layer.update();return b1.capture(rig)

for phase,pose in poses.items():poses[phase]=forward_leg(pose,'l')

shield=ctx.props[b2.SHIELD];sling=b2.L(b2.GEAR['body_sockets']['upper_back_shield_sling']);strap=b2.L(b2.STRAP_PROP)
body=[o for o in ctx.skinned if o.name not in b2.INSIDE_HEAD]+[ctx.props[b1.HELMET]]
# Fixed local angle/offset over the whole action. Try the back-parallel pitch
# first, with a single minimum standoff; never fit a different socket per phase.
fits=[]
for pitch in (-90,-85,-80,-75,-70,-65,-60,-55,-50,-45):
 for stand in range(0,31):
  local=sling@Matrix.Translation((0,stand*.005,-.10))@Matrix.Rotation(math.radians(pitch),4,'X')@strap.inverted()
  total=0
  for phase,pose in poses.items():
   b1.apply_pose(ctx,pose);extra(phase);shield.matrix_world=ctx.rig.matrix_world@ctx.rig.pose.bones['spine_03'].matrix@local;bpy.context.view_layer.update()
   total+=sum(b2.overlap_count(shield,o) for o in body)+b2.overlap_count(shield,extra.shovel)
   if total:break
  if total==0:fits.append((stand*.005,pitch,local));break
 if fits and fits[-1][0]<=.025:break
assert fits,'No fixed back attachment clears the full action within 15cm'
stand,pitch,local=min(fits,key=lambda f:f[0]+abs(f[1]+90)*.001)
data=json.loads((HERE.parent/'b4_dig/dig.json').read_text());action=data['actions'].pop('Hoplite_B4_Dig_Phases');data['actions']['SharedHuman_Dig_R1_Phases']=action
for i,(phase,pose) in enumerate(poses.items()):
 for n in ('thigh_l','calf_l','foot_l'):
  action['rotation_quaternion'][n][i]=list(pose[n][0]);action['location'].setdefault(n,[[0,0,0] for _ in poses])[i]=list(pose[n][1])
 b1.apply_pose(ctx,pose);m=ctx.rig.pose.bones['spine_03'].matrix@local
 data['meta']['objects_armature_space_4x4_row_major'][b2.SHIELD][i]=[v for row in m for v in row]
data['meta']['candidate']='SharedHuman dig R1; author review pending; not installed'
data['meta']['shared_attachment']={'shield':{'bone':'spine_03','local_matrix_rows':[list(r) for r in local],'pitch_deg':pitch,'stand_off_m':stand,'policy':'fixed bone-relative socket throughout motion; unit board fit is separate'}}
data['meta']['source']={'path':'art/hoplite/actions/b4_dig/dig.json','sha256':meta['sha256']}
(HERE/'dig.json').write_text(json.dumps(data,indent=1)+'\n')
report={'source':meta,'shield_fit_candidates':[{'stand_off_m':s,'pitch_deg':p} for s,p,_ in fits],'shield_fit':data['meta']['shared_attachment'],'legs':[],'protected_nonleftleg_pose_max_error':0,'status':'candidate pending rendered inspection/author review'}
for phase,pose in poses.items():
 b1.apply_pose(ctx,pose);r={'phase':phase}
 for s in 'lr':
  hip,knee,ankle=[ctx.rig.matrix_world@ctx.rig.pose.bones[n+'_'+s].head for n in ('thigh','calf','foot')];axis=(ankle-hip).normalized();v=knee-hip-axis*(knee-hip).dot(axis)
  r[s]={'forward_mm':v.dot(b2.FRONT)*1000,'ankle_error_mm':(ankle-Vector(json.loads((HERE/'baseline_probe.json').read_text())['rows'][phase-1]['legs'][s]['ankle'])).length*1000,'sole_mm':b1.sole_min(ctx,s)*1000}
 for n in b1.BODY:
  if n not in ('thigh_l','calf_l','foot_l'):assert min((pose[n][0]-original[phase][n][0]).magnitude,(pose[n][0]+original[phase][n][0]).magnitude)<1e-6 and (pose[n][1]-original[phase][n][1]).length<1e-6
 report['legs'].append(r)
assert min(r['l']['forward_mm'] for r in report['legs'])>20
assert max(r['l']['ankle_error_mm'] for r in report['legs'])<.02
extra.restore();(HERE/'build_checks.json').write_text(json.dumps(report,indent=2)+'\n')
print('DIG_BUILD',json.dumps({'shield_standoff':stand,'shield_pitch':pitch,'left_knee_forward_mm_min':min(r['l']['forward_mm'] for r in report['legs']),'ankle_error_mm_max':max(r['l']['ankle_error_mm'] for r in report['legs'])}),flush=True)
