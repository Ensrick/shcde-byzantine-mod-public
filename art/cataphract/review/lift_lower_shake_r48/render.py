"""R48: lift the horse head, lower it through one side-to-side shake, recover.

Preserve the new static limb fittings; migrate only the source spine/head
relative rotations and couple the rider seat to the native horse torso frame.
Use the existing native cloth bake as sampled evidence, not a fresh simulation.
"""
import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent;WORK=HERE/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/candidates/right_arm_guard_r1')]
import common as c,gear_kit as gk,render_sprites as rs,safe_pose
sys.path.insert(0,str(HERE))
import timing
ref=json.loads((R/'art/horse/kenchoo_coats/darker_black_r43/receipt.json').read_text())['actors'][0]
source=R/ref['scene'];assert c.sha(source)==ref['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source))
motion=json.loads((WORK/'source_motion.json').read_text())
for key in ['source_scene','source_poses','source_recipe']:assert c.sha(R/motion[key])==motion[key+'_sha256']
clothpath=R/'art/cataphract/review/varangian_torso_r1/_work/native_cloak_idle_raw.npz'
cache=np.load(clothpath)['raw'];assert cache.shape==(37,285,3)
scene=bpy.context.scene;scene.render.threads=2
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b')
scene.render.use_motion_blur=False;scene.render.use_border=False
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
assert set(motion['selected_rest'])==set(motion['samples'])
assert all(float(np.abs(np.array(v)-np.array(rig.data.bones[n].matrix_local)).max())<2e-6 for n,v in motion['selected_rest'].items())
assert rig.animation_data is None or rig.animation_data.action is None
assert horse.animation_data.action.name=='Idle'
native_action=horse.animation_data.action
horse_chain=['Neck1','Neck2','Neck3','Head']
native_head=[]
for f in range(101):
 scene.frame_set(f);bpy.context.view_layer.update()
 native_head.append({n:horse.pose.bones[n].matrix_basis.copy() for n in horse_chain})
scene.frame_set(0);bpy.context.view_layer.update()
neutral_world_rot={n:(horse.matrix_world@horse.pose.bones[n].matrix).to_quaternion() for n in horse_chain}
forward=(horse.matrix_world@horse.pose.bones['Head'].head)-(horse.matrix_world@horse.pose.bones['Neck1'].head)
forward.z=0;forward.normalize()
pitch_axis=forward.cross(Vector((0,0,1))).normalized()
native_pitch_total=0.0
for n in horse_chain:
 q=native_head[20][n].to_quaternion()@native_head[0][n].to_quaternion().inverted()
 if q.w<0:q.negate()
 axis,angle=q.to_axis_angle()
 native_pitch_total+=(neutral_world_rot[n]@(axis*angle)).dot(pitch_axis)
assert 0<math.degrees(native_pitch_total)<10,math.degrees(native_pitch_total)
setup=json.loads(rig['cataphract_arm_guard_setup'])
base={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
meshes={o.name:c.mesh_hash(o) for o in scene.objects if o.type=='MESH'}
materials={m.name:c.material_hash(m) for m in bpy.data.materials}
rest={o.name:c.digest({b.name:c.matrix(b.matrix_local) for b in o.data.bones}) for o in scene.objects if o.type=='ARMATURE'}
original_states={o.name:c.state(o) for o in scene.objects if o.type in ['MESH','ARMATURE']}
original_matrices={o.name:o.matrix_world.copy() for o in scene.objects}
initial_frame=scene.frame_current
cloth=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1'];cloth_original=np.array([list(v.co) for v in cloth.data.vertices])
# Fitted drape is exactly the preserved native bake's first sample. A different
# garment cannot borrow these old samples merely because the vertex count fits.
cloth_error=float(np.abs(cloth_original-cache[0]).max());assert cloth_error<2e-6,cloth_error
scene.frame_set(0);bpy.context.view_layer.update()
horse0=horse.matrix_world@horse.pose.bones['Torso2'].matrix
rig0=original_matrices[rig.name]
scene.frame_set(initial_frame);bpy.context.view_layer.update()
head0=rig.matrix_world@rig.pose.bones['Head'].matrix;spine0=rig.matrix_world@rig.pose.bones['spine_03'].matrix
forearm0=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix
shield=bpy.data.objects['Cataphract_Shield']
assert sum(o.type=='MESH' and not o.hide_render for o in shield.children)>=3
cam=gk.ensure_camera('Cataphract_Lift_Lower_Shake_R48')
labels=['Front','Front right','Right','Rear right','Rear','Rear left','Left','Front left']
angles=[0,45,90,135,180,225,270,315]
def world_mesh(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles()
 q=np.array([list(e.matrix_world@v.co) for v in me.vertices]);t=[tuple(p.vertices) for p in me.loop_triangles];e.to_mesh_clear()
 return q,t
def tree(o):
 q,t=world_mesh(o);return BVHTree.FromPolygons(q,t,all_triangles=True)
checks=[];observations=[]

def interpolated(values,phase):
 i=int(math.floor(phase));u=phase-i
 a=Matrix(values[i%len(values)]);b=Matrix(values[(i+1)%len(values)])
 la,qa,sa=a.decompose();lb,qb,sb=b.decompose()
 return Matrix.LocRotScale(la.lerp(lb,u),qa.slerp(qb,u),sa.lerp(sb,u))
def apply(phase):
 seconds=phase/timing.FPS
 rider_phase,frame,head_frame,gain=timing.clocks(seconds,MODE)
 horse.animation_data.action=native_action
 scene.frame_set(int(frame),subframe=frame-int(frame));bpy.context.view_layer.update()
 expected_body={b.name:b.matrix_basis.copy() for b in horse.pose.bones if b.name not in horse_chain}
 for n in horse_chain:
  # Replace the normal head sway; do not add a shake on top of two sways.
  baseline=native_head[0][n]
  values=[sample[n] for sample in native_head]
  i=min(int(head_frame),99);u=head_frame-i
  q=values[i].to_quaternion().slerp(values[i+1].to_quaternion(),u)
  delta=q@values[0].to_quaternion().inverted()
  if delta.w<0:delta.negate()
  axis,angle=delta.to_axis_angle()
  if MODE=='head_shake':
   # Native endpoint coordinates identify the coordinated head/neck motion.
   # Remove its nodding component in the measured horse anatomical frame,
   # then oscillate yaw/roll to both sides; never translate the head separately.
   world_vector=neutral_world_rot[n]@(axis*angle)
   world_vector-=pitch_axis*world_vector.dot(pitch_axis)
   # Lift/lower the complete fixed-length neck chain, not just the poll.
   # This redistributes the measured native total pitch across the joints.
   world_vector=world_vector*gain+pitch_axis*(native_pitch_total*timing.LIFT_GAIN*timing.lift_amount(seconds)*timing.PITCH_WEIGHTS[n])
   local_vector=neutral_world_rot[n].inverted()@world_vector
   angle=local_vector.length
   axis=local_vector.normalized() if angle>1e-8 else Vector((1,0,0))
   amplified=Quaternion(axis,angle)
  else:amplified=Quaternion(axis,angle*gain)
  loc,rot,scale=baseline.decompose()
  horse.pose.bones[n].matrix_basis=Matrix.LocRotScale(loc,rot@amplified,scale)
 bpy.context.view_layer.update()
 horse_body_error=max(max(abs(horse.pose.bones[n].matrix_basis[i][j]-m[i][j]) for i in range(4) for j in range(4)) for n,m in expected_body.items())
 assert horse_body_error<2e-6,horse_body_error
 # Render evaluation replays assigned action channels and would erase these
 # manual head deltas. Freeze this complete native sample for all cameras;
 # reassign the untouched donor before evaluating the next time sample.
 horse.animation_data.action=None
 bpy.context.view_layer.update()
 seat=(horse.matrix_world@horse.pose.bones['Torso2'].matrix)@horse0.inverted()
 rig.matrix_world=seat@rig0
 for n,values in motion['samples'].items():
  delta=interpolated(values,rider_phase)@Matrix(values[0]).inverted()
  rig.pose.bones[n].matrix_basis=delta@base[n]
 bpy.context.view_layer.update()
 head=(rig.matrix_world@rig.pose.bones['Head'].matrix)@head0.inverted()
 chest=(rig.matrix_world@rig.pose.bones['spine_03'].matrix)@spine0.inverted()
 arm=(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix)@forearm0.inverted()
 for name in ['Cataphract_Plume']:
  bpy.data.objects[name].matrix_world=head@original_matrices[name]
 bpy.data.objects['Cataphract_Cloak_Brooch'].matrix_world=chest@original_matrices['Cataphract_Cloak_Brooch']
 shield.matrix_world=arm@original_matrices[shield.name]
 cloth_phase=rider_phase*3;i=int(cloth_phase);u=cloth_phase-i
 cloth.data.vertices.foreach_set('co',((1-u)*cache[i]+u*cache[i+1]).ravel());cloth.data.update()
 cloth.matrix_world=seat@original_matrices[cloth.name]
 bpy.context.view_layer.update()
 protected_error=max(max(abs(rig.pose.bones[n].matrix_basis[i][j]-m[i][j]) for i in range(4) for j in range(4)) for n,m in base.items() if n not in motion['samples'])
 assert protected_error<2e-6,protected_error
 safety=safe_pose.require_safe(rig,setup)
 # Keep measurements separate from quality and inherited intentional contacts.
 intersections={}
 for name in ['Cataphract_Varangian_Torso_R1',coats_body,'Cataphract_R7_Hind_Quarter_Armor']:
  intersections[name]=len(tree(cloth).overlap(tree(bpy.data.objects[name])))
 cape_shield=sum(len(tree(cloth).overlap(tree(o))) for o in shield.children if o.type=='MESH' and not o.hide_render)
 head_angles={n:math.degrees(horse.pose.bones[n].matrix_basis.to_quaternion().angle) for n in horse_chain}
 assert head_angles['Head']<23 and head_angles['Neck1']<14 and head_angles['Neck2']<10 and head_angles['Neck3']<10,head_angles
 checks.append({'idle':MODE,'phase':phase+1,'seconds':seconds,'rider_phase':rider_phase,'horse_frame':frame,'native_head_frame':head_frame,'head_gain':gain,'horse_body_basis_error':horse_body_error,'horse_head_local_angles_deg':head_angles,'protected_limb_basis_error':protected_error,'arm_guard':safety,'cape_surface_triangle_pairs':intersections,'cape_shield_pairs':cape_shield})
 observations.append({'idle':MODE,'phase':phase+1,'hand_l':c.matrix(rig.matrix_world@rig.pose.bones['hand_l'].matrix),
  'hand_r':c.matrix(rig.matrix_world@rig.pose.bones['hand_r'].matrix),'head':c.matrix(rig.matrix_world@rig.pose.bones['Head'].matrix),
  'seat':c.matrix(seat),'shield':c.matrix(shield.matrix_world),'horse_head_world':c.matrix(horse.matrix_world@horse.pose.bones['Head'].matrix),'horse_head_tip_world':list(horse.matrix_world@horse.pose.bones['Head'].tail)})
 return frame
coats_body='Kenchoo_Body_CC0_Gaits_PROOF'
render_checks=[]
def render_checked(path,resolution):
 key=str(path.relative_to(HERE)).replace('\\','/')
 before={o.name:{b.name:b.matrix.copy() for b in o.pose.bones} for o in [rig,horse]}
 gk.render_png(cam,path,resolution)
 bpy.context.view_layer.update()
 drift=max(max(abs(o.pose.bones[n].matrix[i][j]-m[i][j]) for i in range(4) for j in range(4)) for o in [rig,horse] for n,m in before[o.name].items())
 assert drift<2e-6,('Render reset motion',str(path),drift)
 render_checks.append({'image':str(path.relative_to(HERE)),'post_render_pose_max_error':drift})
for MODE in ['head_shake']:
 phases=range(timing.COUNT)
 for phase in phases:
  apply(phase)
  if '--verify-only' in sys.argv or phase not in timing.review_phases(MODE):continue
  out=HERE/'frames'/MODE;out.mkdir(parents=True,exist_ok=True)
  gk.aim_camera(cam,Vector((0,-.02,1.28)),(.72,.7,-.24),3.35)
  render_checked(out/f'full_p{phase:02d}.png',(512,512))
  # Second view resolves the actual horse head and bridle, from the other side.
  gk.aim_camera(cam,Vector((0,-1.08,1.58)),(-.6,.8,-.13),1.25)
  render_checked(out/f'head_p{phase:02d}.png',(384,384))
  print('## separated idle rendered',MODE,phase+1,flush=True)
# Restore and verify all approved geometry/materials/poses, not just source files.
horse.animation_data.action=native_action
scene.frame_set(initial_frame)
for n in motion['samples']:rig.pose.bones[n].matrix_basis=base[n]
for name,m in original_matrices.items():bpy.data.objects[name].matrix_world=m
cloth.data.vertices.foreach_set('co',cloth_original.ravel());cloth.data.update();bpy.context.view_layer.update()
assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in meshes.items())
assert all(c.material_hash(bpy.data.materials[n])==h for n,h in materials.items())
assert all(c.digest({b.name:c.matrix(b.matrix_local) for b in bpy.data.objects[n].data.bones})==h for n,h in rest.items())
assert c.sha(source)==ref['scene_sha256']
(HERE/('verify.json' if '--verify-only' in sys.argv else 'manifest.json')).write_text(json.dumps({'source':ref['scene'],
 'source_sha256':ref['scene_sha256'],'motion':motion,'native_cloth_cache':str(clothpath.relative_to(R)),
 'native_cloth_cache_sha256':c.sha(clothpath),'cloth_first_sample_drift_m':cloth_error,'checks':checks,'observations':observations,'post_render_checks':render_checks,
 'review_phases':{'head_shake':timing.review_phases('head_shake')},'review_durations_ms':{'head_shake':timing.durations('head_shake')},'period_ms':3600,'check_step_ms':50,'rider_period_seconds':timing.PERIOD,'horse_body_period_seconds':timing.HORSE_PERIOD,
 'horse_head_source':'R47 lateral source adaptation preserved. Measured native frame-20 total pitch scaled 2.2, distributed across Neck1/2/3/Head with weights .28/.20/.12/.40. Lift/lower envelope 0,+1,-.65,-.2,0 at .5,.85,1.2,1.5,1.8 seconds. Same rare single side-to-side burst; no continuing head sway underneath. Native joint translations/scales preserved; gentle turn remains R46.',
 'native_total_pitch_degrees':math.degrees(native_pitch_total),'lift_gain':timing.LIFT_GAIN,'pitch_weights':timing.PITCH_WEIGHTS,'lift_knots':timing.LIFT_KNOTS,
 'review_cameras':{'full':{'center':[0,-.02,1.28],'direction':[.72,.7,-.24],'ortho_scale':3.35,'resolution':[512,512]},'head':{'center':[0,-1.08,1.58],'direction':[-.6,.8,-.13],'ortho_scale':1.25,'resolution':[384,384]}},
 'scope':'Lift/lower added to R47 single side-to-side shake, fixed-length coordinated neck chain with center recovery. Gentle turn and rare selector unchanged. Rider/cloth 3.6 seconds, horse body 1.8 seconds, protected limbs/fingers and appearance retained. Cached cloak not a new simulation; barding skinned, plume rigid. Sprite/carrier/runtime integration pending visual approval.',
 'checks_coverage':'Source unchanged; all stored geometry/UVs/weights/rest and materials preserved after playback. Current native arm guard each phase; cape triangle contacts recorded, not proof of full collision freedom.',
 'author_review':'Pending resting-idle visual review','installed':False},indent=2))
