"""Preview existing idle motion on the approved R43 mace/round-shield assembly.

Preserve the new static limb fittings; migrate only the source spine/head
relative rotations and couple the rider seat to the native horse torso frame.
Use the existing native cloth bake as sampled evidence, not a fresh simulation.
"""
import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent;WORK=HERE/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/candidates/right_arm_guard_r1')]
import common as c,gear_kit as gk,render_sprites as rs,safe_pose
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
cam=gk.ensure_camera('Cataphract_Current_Rest_R44')
labels=['Front','Front right','Right','Rear right','Rear','Rear left','Left','Front left']
angles=[0,45,90,135,180,225,270,315]
def world_mesh(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles()
 q=np.array([list(e.matrix_world@v.co) for v in me.vertices]);t=[tuple(p.vertices) for p in me.loop_triangles];e.to_mesh_clear()
 return q,t
def tree(o):
 q,t=world_mesh(o);return BVHTree.FromPolygons(q,t,all_triangles=True)
checks=[];observations=[]
def apply(phase):
 t=2*math.pi*phase/12;frame=30*(.5-.5*math.cos(t))
 scene.frame_set(int(frame),subframe=frame-int(frame));bpy.context.view_layer.update()
 seat=(horse.matrix_world@horse.pose.bones['Torso2'].matrix)@horse0.inverted()
 rig.matrix_world=seat@rig0
 for n,values in motion['samples'].items():
  delta=Matrix(values[phase])@Matrix(values[0]).inverted()
  rig.pose.bones[n].matrix_basis=delta@base[n]
 bpy.context.view_layer.update()
 head=(rig.matrix_world@rig.pose.bones['Head'].matrix)@head0.inverted()
 chest=(rig.matrix_world@rig.pose.bones['spine_03'].matrix)@spine0.inverted()
 arm=(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix)@forearm0.inverted()
 for name in ['Cataphract_Plume']:
  bpy.data.objects[name].matrix_world=head@original_matrices[name]
 bpy.data.objects['Cataphract_Cloak_Brooch'].matrix_world=chest@original_matrices['Cataphract_Cloak_Brooch']
 shield.matrix_world=arm@original_matrices[shield.name]
 cloth.data.vertices.foreach_set('co',cache[phase*3].ravel());cloth.data.update()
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
 checks.append({'phase':phase+1,'horse_frame':frame,'protected_limb_basis_error':protected_error,'arm_guard':safety,'cape_surface_triangle_pairs':intersections,'cape_shield_pairs':cape_shield})
 observations.append({'phase':phase+1,'hand_l':c.matrix(rig.matrix_world@rig.pose.bones['hand_l'].matrix),
  'hand_r':c.matrix(rig.matrix_world@rig.pose.bones['hand_r'].matrix),'head':c.matrix(rig.matrix_world@rig.pose.bones['Head'].matrix),
  'seat':c.matrix(seat),'shield':c.matrix(shield.matrix_world)})
 return frame
coats_body='Kenchoo_Body_CC0_Gaits_PROOF'
phases=range(12) if '--probe' not in sys.argv else [0,3,6,9]
for phase in phases:
 apply(phase)
 if '--fullhorse-only' in sys.argv:
  gk.aim_camera(cam,Vector((0,-.02,1.28)),(.72,.7,-.24),3.35)
  path=HERE/'frames'/f'full_motion_p{phase:02d}.png';path.parent.mkdir(exist_ok=True)
  gk.render_png(cam,path,(512,512))
  print('## full horse rest phase rendered',phase+1,flush=True)
  continue
 for facing,angle in enumerate(angles):
  if '--probe' in sys.argv and facing not in [0,2,4,6]:continue
  if '--repair-close' in sys.argv and facing not in [3,5]:continue
  a=math.radians(angle);direction=(math.sin(a),math.cos(a),-.16)
  target=Vector((0,-.02,2.06 if facing in [3,5] else 1.91));gk.aim_camera(cam,target,direction,1.70)
  path=HERE/'frames'/f'close_f{facing}_p{phase:02d}.png';path.parent.mkdir(exist_ok=True)
  gk.render_png(cam,path,(640,640))
  if phase==0 and '--repair-close' not in sys.argv:
   gk.aim_camera(cam,Vector((0,-.02,1.28)),direction,3.35)
   gk.render_png(cam,HERE/'frames'/f'full_f{facing}.png',(640,640))
 print('## current rest phase rendered',phase+1,flush=True)
# Restore and verify all approved geometry/materials/poses, not just source files.
scene.frame_set(initial_frame)
for n in motion['samples']:rig.pose.bones[n].matrix_basis=base[n]
for name,m in original_matrices.items():bpy.data.objects[name].matrix_world=m
cloth.data.vertices.foreach_set('co',cloth_original.ravel());cloth.data.update();bpy.context.view_layer.update()
assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in meshes.items())
assert all(c.material_hash(bpy.data.materials[n])==h for n,h in materials.items())
assert all(c.digest({b.name:c.matrix(b.matrix_local) for b in bpy.data.objects[n].data.bones})==h for n,h in rest.items())
assert c.sha(source)==ref['scene_sha256']
(HERE/('probe.json' if '--probe' in sys.argv else 'full_horse_manifest.json' if '--fullhorse-only' in sys.argv else 'framing_manifest.json' if '--repair-close' in sys.argv else 'manifest.json')).write_text(json.dumps({'source':ref['scene'],
 'source_sha256':ref['scene_sha256'],'motion':motion,'native_cloth_cache':str(clothpath.relative_to(R)),
 'native_cloth_cache_sha256':c.sha(clothpath),'cloth_first_sample_drift_m':cloth_error,'checks':checks,'observations':observations,
 'phases':[p+1 for p in phases],'period_ms':1800,'phase_ms':150,'labels':labels,'camera_angles':angles,
 'close_camera_centers':{str(f):[0,-.02,2.06 if f in [3,5] else 1.91] for f in range(8)},
 'scope':'Existing horse Idle 0-30 eased out/back and inherited spine/head motion on approved R43 stance. Current limb bases and original fingers preserved; seated root and props follow measured native frames. Replayed original native cloak samples, not a rebake on the changed equipment. Barding is skinned; plume follows head rigidly. Mace/round shield only; lance, alternate shields, fresh cloth physics and carrier table integration pending.',
 'checks_coverage':'Source unchanged; all stored geometry/UVs/weights/rest and materials preserved after playback. Current native arm guard each phase; cape triangle contacts recorded, not proof of full collision freedom.',
 'author_review':'Pending resting-idle visual review','installed':False},indent=2))
