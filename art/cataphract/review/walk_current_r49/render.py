"""Current protected Cataphract on the registered complete native walk.

Preview only: existing fitted cloak drape follows the chest, not an idle-cache
substitution or a newly certified walk cloth simulation. No sprite writes.
"""
import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/candidates/right_arm_guard_r1'),str(R/'art/border_rider')]
import common as c,gear_kit as gk,render_sprites as rs,safe_pose,br_common as br
sys.path.insert(0,str(H));import barding
ref=json.loads((R/'art/horse/kenchoo_coats/darker_black_r43/receipt.json').read_text())['actors'][0]
donor=json.loads((H/'walk_source_check.json').read_text())
source=R/ref['scene'];proof=R/donor['proof']
assert c.sha(source)==ref['scene_sha256'];assert c.sha(proof)==donor['proof_sha256']
assert donor['rest_matrix_max_error']<2e-6 and donor['hierarchy_matches']
bpy.ops.wm.open_mainfile(filepath=str(source))
with bpy.data.libraries.load(str(proof),link=False) as (src,dst):dst.actions=[donor['action']]
walk=dst.actions[0]
scene=bpy.context.scene
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
native_idle=horse.animation_data.action
base={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
meshes={o.name:c.mesh_hash(o) for o in scene.objects if o.type=='MESH'}
materials={m.name:c.material_hash(m) for m in bpy.data.materials}
orig={o.name:o.matrix_world.copy() for o in scene.objects}
initial_frame=scene.frame_current
setup=json.loads(rig['cataphract_arm_guard_setup'])
scene.frame_set(0);bpy.context.view_layer.update()
horse0=horse.matrix_world@horse.pose.bones['Torso2'].matrix
rig0=rig.matrix_world.copy()
world0={n:rig.matrix_world@rig.pose.bones[n].matrix for n in ['spine_03','Head','lowerarm_l']}
cloth=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1'];shield=bpy.data.objects['Cataphract_Shield']
cloth_modifiers={m.name:(m.show_viewport,m.show_render) for m in cloth.modifiers if m.type=='CLOTH'}
for m in cloth.modifiers:
 if m.type=='CLOTH':m.show_viewport=False;m.show_render=False
skin_repair=barding.install(horse)
# Full native walk samples drive the seat and the existing bounce-absorption
# spring. This is a mounted adaptation, not a claimed library rider animation.
saddles=[]
horse.animation_data.action=walk
for phase in range(32):
 scene.frame_set(phase);bpy.context.view_layer.update()
 saddles.append((horse.matrix_world@horse.pose.bones['Torso2'].matrix)@horse0.inverted())
absorb=br.absorb_pitch(saddles)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b')
scene.render.threads=2;scene.render.use_motion_blur=False;scene.render.use_border=False
cam=gk.ensure_camera('Cataphract_Walk_Current_R49')
checks=[];render_checks=[];points=[]

def tree(ob):
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles()
 q=[e.matrix_world@v.co for v in me.vertices];t=[tuple(p.vertices) for p in me.loop_triangles];e.to_mesh_clear()
 return BVHTree.FromPolygons(q,t,all_triangles=True)

def apply(phase):
 horse.animation_data.action=walk;scene.frame_set(phase);bpy.context.view_layer.update()
 expected={b.name:b.matrix_basis.copy() for b in horse.pose.bones}
 horse.animation_data.action=None;bpy.context.view_layer.update()
 seat=(horse.matrix_world@horse.pose.bones['Torso2'].matrix)@horse0.inverted()
 rig.matrix_world=seat@rig0
 for n,m in base.items():rig.pose.bones[n].matrix_basis=m
 bpy.context.view_layer.update()
 # Steady the complete torso against mount pitch/roll; retain the approved
 # posture and original limb/digit bases. Distribute across three spine joints
 # exactly as the mounted source body solver does (30/35/35).
 steady=seat.to_quaternion().inverted()
 counter=Quaternion().slerp(steady,br.STEADY)
 axis=(horse0.to_quaternion()@Vector((1,0,0))).normalized()
 bounce=Quaternion(axis,absorb[phase%32])
 delta=bounce@counter
 for n,w in [('spine_01',.30),('spine_02',.35),('spine_03',.35)]:
  b=rig.pose.bones[n];rot=(rig.matrix_world@b.matrix).to_quaternion()
  local=rot.inverted()@Quaternion().slerp(delta,w)@rot
  loc,q,scale=base[n].decompose();b.matrix_basis=Matrix.LocRotScale(loc,q@local,scale)
  bpy.context.view_layer.update()
 head=rig.matrix_world@rig.pose.bones['Head'].matrix
 hd=world0['Head'].to_quaternion()@head.to_quaternion().inverted()
 for n in ['neck_01','Head']:
  b=rig.pose.bones[n];rot=(rig.matrix_world@b.matrix).to_quaternion()
  local=rot.inverted()@Quaternion().slerp(hd,.5)@rot
  loc,q,scale=base[n].decompose();b.matrix_basis=Matrix.LocRotScale(loc,q@local,scale)
  bpy.context.view_layer.update()
 head=(rig.matrix_world@rig.pose.bones['Head'].matrix)@world0['Head'].inverted()
 chest=(rig.matrix_world@rig.pose.bones['spine_03'].matrix)@world0['spine_03'].inverted()
 arm=(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix)@world0['lowerarm_l'].inverted()
 bpy.data.objects['Cataphract_Plume'].matrix_world=head@orig['Cataphract_Plume']
 bpy.data.objects['Cataphract_Cloak_Brooch'].matrix_world=chest@orig['Cataphract_Cloak_Brooch']
 shield.matrix_world=arm@orig[shield.name]
 cloth.matrix_world=chest@orig[cloth.name]
 bpy.context.view_layer.update()
 edited={'spine_01','spine_02','spine_03','neck_01','Head'}
 protected=max(max(abs(rig.pose.bones[n].matrix_basis[i][j]-m[i][j]) for i in range(4) for j in range(4)) for n,m in base.items() if n not in edited)
 horse_error=max(max(abs(horse.pose.bones[n].matrix_basis[i][j]-m[i][j]) for i in range(4) for j in range(4)) for n,m in expected.items())
 assert protected<2e-6 and horse_error<2e-6
 safety=safe_pose.require_safe(rig,setup)
 contacts={}
 cape=tree(cloth)
 for n in ['Cataphract_Varangian_Torso_R1','Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_R7_Hind_Quarter_Armor']:
  contacts[n]=len(cape.overlap(tree(bpy.data.objects[n])))
 checks.append({'phase':phase,'seconds':phase/40,'native_horse_basis_error':horse_error,'protected_limb_basis_error':protected,'chest_absorb_deg':math.degrees(absorb[phase%32]),'arm_guard':safety,'cape_triangle_pairs':contacts})
 points.append({'phase':phase,'seat':c.matrix(seat),'hands':{n:c.matrix(rig.matrix_world@rig.pose.bones[n].matrix) for n in ['hand_l','hand_r']},'spine':c.matrix(rig.matrix_world@rig.pose.bones['spine_03'].matrix),'horse_head':c.matrix(horse.matrix_world@horse.pose.bones['Head'].matrix)})

def render(view,path):
 before={o.name:{b.name:b.matrix.copy() for b in o.pose.bones} for o in [rig,horse]}
 direction=(.72,.7,-.24) if view=='quarter' else (1,0,-.16)
 gk.aim_camera(cam,Vector((0,-.02,1.28)),direction,3.45)
 gk.render_png(cam,path,(640,640));bpy.context.view_layer.update()
 drift=max(max(abs(o.pose.bones[n].matrix[i][j]-m[i][j]) for i in range(4) for j in range(4)) for o in [rig,horse] for n,m in before[o.name].items())
 assert drift<2e-6,('Render reset',path,drift)
 render_checks.append({'image':str(path.relative_to(H)),'pose_error':drift})

for phase in range(33):
 apply(phase)
 if phase==32 or '--verify-only' in sys.argv or ('--probe' in sys.argv and phase not in [0,18,21,31]):continue
 for view in ['quarter','side']:
  out=H/'frames'/view;out.mkdir(parents=True,exist_ok=True)
  render(view,out/f'p{phase:02d}.png')
 print('## current mounted walk',phase+1,'of 32',flush=True)
loop_error=max(float(np.abs(np.array(points[0][k])-np.array(points[-1][k])).max()) for k in ['seat','spine','horse_head'])
assert loop_error<2e-5,loop_error
horse.animation_data.action=native_idle;scene.frame_set(initial_frame)
for n,m in base.items():rig.pose.bones[n].matrix_basis=m
for n,m in orig.items():bpy.data.objects[n].matrix_world=m
for n,(v,r) in cloth_modifiers.items():cloth.modifiers[n].show_viewport=v;cloth.modifiers[n].show_render=r
barding.restore(skin_repair,horse)
bpy.context.view_layer.update()
drifted=[n for n,h in meshes.items() if c.mesh_hash(bpy.data.objects[n])!=h]
assert not drifted,('Restored mesh drift',drifted)
assert all(c.material_hash(bpy.data.materials[n])==h for n,h in materials.items())
assert c.sha(source)==ref['scene_sha256'] and c.sha(proof)==donor['proof_sha256']
manifest_name='verify.json' if '--verify-only' in sys.argv else 'probe_manifest.json' if '--probe' in sys.argv else 'manifest.json'
(H/manifest_name).write_text(json.dumps({'source':ref,'donor':{k:v for k,v in donor.items() if k!='current_visible_objects'},'period_seconds':.8,'fps':40,'samples':32,'checks':checks,'post_render_checks':render_checks,'loop_error':loop_error,'barding_skin_repair':[{k:v for k,v in item.items() if k not in ['original_co','weights']} for item in skin_repair],'preservation':'Original mesh, UVs, weights, materials restored unchanged; source files unchanged; all protected limb/finger bases unchanged at every sample. Exact registered horse action evaluated and post-render verified. Disposable trunk-only barding skin preserves the protected resting surface mathematically, original weights/coordinates restored afterward.','cloth':'Existing fitted rest drape carried by chest. No idle-cache borrowed. New walk cloak/barding/plume physics pending.','motion':'Native registered four-beat walk, torso/neck distributed stabilization plus shared mounted spring driven by native saddle elevation. Current limb/weapon mounts retained. Not a UAL riding clip.','author_review':'PROPOSED; not yet approved','installed':False},indent=2))
print('## Current walk verified, loop error',loop_error,flush=True)
