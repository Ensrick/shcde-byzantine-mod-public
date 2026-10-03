"""Separate guarded Cataphract rest fitting; no production or game edits."""
import bpy,sys,json,math,hashlib,os,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
HERE=Path(__file__).resolve().parent;R=HERE.parents[3]
OUT=R/'art/cataphract/review/right_arm_guard_r1';OUT.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(HERE),str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import controls,guard,safe_pose,gear_kit as gk,render_sprites as rs
contract=json.loads((HERE/'contract.json').read_text());source=R/contract['source']
assert hashlib.sha256(source.read_bytes()).hexdigest()==contract['source_sha256']
print('## build pid',os.getpid(),flush=True)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene=bpy.context.scene
base={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
orig_rest={b.name:b.matrix_local.copy() for b in rig.data.bones}
def geo(o):
 return hashlib.sha256(json.dumps({'co':[list(v.co) for v in o.data.vertices],'poly':[list(p.vertices) for p in o.data.polygons],
  'uv':[[list(v.uv) for v in l.data] for l in o.data.uv_layers],'mi':[p.material_index for p in o.data.polygons],
  'materials':[m.name if m else None for m in o.data.materials]},sort_keys=True).encode()).hexdigest()
geometry={o.name:geo(o) for o in scene.objects if o.type=='MESH'}
bad=guard.inspect(rig)
assert not bad['pass'],'Known rejected wrist-in-chest scene must fail'
hand_before=rig.matrix_world@rig.pose.bones['hand_r'].matrix
mace=bpy.data.objects['Cataphract_Mace'];mount=hand_before.inverted()@mace.matrix_world
rig.animation_data.action=None
for n in ('upperarm_r','lowerarm_r','hand_r'):rig.pose.bones[n].matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.update()
# Calibrate a straight wrist from this source's unchanged MCP landmark, not
# an assumed bone axis or a copied asymmetric left-hand frame.
H=rig.pose.bones['hand_r'].matrix.to_3x3().normalized()
L=rig.pose.bones['lowerarm_r'].matrix.to_3x3().normalized()
kn=(rig.pose.bones['middle_01_r'].head-rig.pose.bones['hand_r'].head).normalized()
neutral=kn.rotation_difference(L.col[1]).to_matrix()@H
neutral_end=rig.data.bones['lowerarm_r'].matrix_local.to_3x3()@L.inverted()@neutral
rig.pose.bones['hand_r'].matrix=Matrix.Translation(rig.pose.bones['hand_r'].head)@neutral.to_4x4()
bpy.context.view_layer.update()
mesh_before={o.name:gk.world_mesh(o)[0] for o in scene.objects if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers)}
setup=controls.install(rig,'arm','r',neutral_end)
errors={n:float(abs(gk.world_mesh(bpy.data.objects[n])[0]-q).max()) for n,q in mesh_before.items() if len(q)}
assert max(errors.values())<5e-6,errors

def arm_frame(u,v):
 u=Vector(u).normalized();v=Vector(v).normalized();hinge=u.cross(v).normalized()
 ref_u=rig.data.bones['upperarm_r'].matrix_local.to_3x3().normalized()
 ref_f=rig.data.bones['lowerarm_r'].matrix_local.to_3x3().normalized()
 bind=ref_u.col[1].cross(ref_f.col[1]).normalized()
 return controls.frame(hinge,u)@controls.frame(bind,ref_u.col[1]).inverted()@ref_u,math.degrees(u.angle(v))

def apply(Rot,flex,twist=20):
 controls.set_pose(rig,setup,flex=flex,twist=twist)
 name=setup['controls']['Proximal'];pb=rig.pose.bones[name]
 orig=rig.data.bones['upperarm_r'].matrix_local.to_3x3()
 prox=rig.data.bones[name].matrix_local.to_3x3()
 desired=Rot@orig.inverted()@prox
 local_rest=pb.parent.bone.matrix_local.inverted()@pb.bone.matrix_local
 angles=[math.degrees(a) for a in ((pb.parent.matrix@local_rest).to_3x3().inverted()@desired).to_euler('XYZ')]
 controls.set_pose(rig,setup,proximal=angles,flex=flex,twist=twist)
 mace.matrix_world=(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@mount
 bpy.context.view_layer.update()
 return angles

# Rotate the COMPLETE arm away from the torso. Elbow bending is a single hinge;
# the hand follows naturally, and no bone is translated, stretched or rewrapped.
Rot,flex=arm_frame((-.45,-.05,-.89),(-.10,-.96,-.18))
angles=apply(Rot,flex)
report=guard.inspect(rig)
safe_pose.install_socket(rig,mace,mount)
safe_pose.require_safe(rig,setup)
print('## baseline',json.dumps(bad),flush=True)
print('## corrected',json.dumps(report),flush=True)
print('## controls',angles,flex,flush=True)
# Save a diagnostic even if it fails; it must not be labelled a passing result.
for n,m in orig_rest.items():assert max(abs(m[i][j]-rig.data.bones[n].matrix_local[i][j]) for i in range(4) for j in range(4))<2e-6,n
for n,g in geometry.items():assert geo(bpy.data.objects[n])==g,n
for n,m in base.items():
 if n not in setup['originals']:assert max(abs(m[i][j]-rig.pose.bones[n].matrix_basis[i][j]) for i in range(4) for j in range(4))<3e-6,n
FILE=OUT/'_work/cataphract_guarded_rest_r1.blend';FILE.parent.mkdir(exist_ok=True)
rig['cataphract_arm_guard_setup']=json.dumps(setup)
rig['cataphract_arm_guard_profile']='mounted mace rest; no historical action migration'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True)
record={'contract':contract,'scene':str(FILE.relative_to(R)),'sha256':hashlib.sha256(FILE.read_bytes()).hexdigest(),
 'setup':setup,'before':bad,'after':report,'controls':{'shoulder':angles,'flex':flex,'twist':20,'wrist':[0,0,0]},
 'neutral_insertion_error_m':errors,'original_geometry':geometry,'protected_poses':{n:list(map(list,m)) for n,m in base.items()},
 'original_rest':{n:list(map(list,m)) for n,m in orig_rest.items()},'mount':list(map(list,mount)),
 'coverage':'One static mace rest. Other actions and changed-pose cloth collisions not yet checked.','author_review':'pending','installed':False}
(OUT/'manifest.json').write_text(json.dumps(record,indent=2))
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset'])
scene.render.threads=2;scene.render.use_motion_blur=False;scene.render.use_border=False
tt=bpy.data.objects['Review_Turntable'];cam=gk.ensure_camera('Cataphract_Arm_Review')
frames=OUT/'frames';frames.mkdir(exist_ok=True)
hide=['Cataphract_Shield','Cataphract_Native_Cloth_Cloak_R1'];vis={n:bpy.data.objects[n].hide_render for n in hide}
for n in hide:bpy.data.objects[n].hide_render=True
for label,facing in [('front',3),('right_side',1),('threequarter',2),('back',7)]:
 tt.rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update()
 points=np.array([list(rig.matrix_world@rig.pose.bones[n].head) for n in ('upperarm_r','lowerarm_r','hand_r','spine_03','pelvis')])
 target=Vector(points.mean(axis=0));target.z=1.83
 direction=Vector((0,math.cos(math.radians(10)),-math.sin(math.radians(10))))
 gk.aim_camera(cam,target,direction,1.03)
 gk.render_png(cam,frames/f'{label}.png',(800,800))
 print('## rendered',label,flush=True)
tt.rotation_euler.z=0
for n,v in vis.items():bpy.data.objects[n].hide_render=v
print('## candidate complete',flush=True)
