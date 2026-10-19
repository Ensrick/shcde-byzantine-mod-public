"""Exact approved four-limb climb; only replace carried sword with belt axe."""
import bpy, sys, json, math
from pathlib import Path
from mathutils import Matrix, Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
assert sha(SOURCE)==SOURCE_SHA and sha(AXE)==AXE_SHA
appearance=R/'art/varangian/review/axe_combat_idle_r1/candidate_a.blend'
assert sha(appearance)=='b7d380a4275afd75774680b5fb13d91f7fc15994d4822b608dfabea80006bed8'
bpy.ops.wm.open_mainfile(filepath=str(appearance),load_ui=False);bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
normalrig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];normalarms=bpy.data.objects['Male_Peasant_Arms']
normal={b.name:b.matrix_basis.copy() for b in normalrig.pose.bones if b.name.endswith('_l') and b.name.startswith(('index','middle','ring','pinky','thumb'))}
mask_index=normalarms.vertex_groups['Varangian_Armour_Shown'].index
mask=[sum(g.weight for g in v.groups if g.group==mask_index) for v in normalarms.data.vertices]
assert len(normal)==20
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;sc.frame_set(0)
bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
arms=bpy.data.objects['Male_Peasant_Arms'];assert len(mask)==len(arms.data.vertices)
group=arms.vertex_groups['Varangian_Armour_Shown'];before=[sum(g.weight for g in v.groups if g.group==group.index) for v in arms.data.vertices]
group.remove(list(range(len(mask))))
for i,w in enumerate(mask):
    if w:group.add([i],w,'REPLACE')
original_action=rig.animation_data.action;original_action.use_fake_user=True
action=original_action.copy();action.name='Axe four-limb climb with normal left fist'
for fc in list(action.fcurves):
    if any(fc.data_path.startswith('pose.bones["'+n+'"]') for n in normal):action.fcurves.remove(fc)
rig.animation_data.action=action
for n,m in normal.items():rig.pose.bones[n].matrix_basis=m
record('hand_restore.json',dict(normal_source=str(appearance),normal_source_sha256=sha(appearance),left_fingers={n:[list(r) for r in m] for n,m in normal.items()},mask_weights=mask,changed_mask_vertices=sum(a!=b for a,b in zip(mask,before)),wrist_and_arm_trajectories='Protected exact original R25',allowed_changes='20 left digit bases and current approved hand visibility mask; no new anatomy or wrist solve.'))
axe=bpy.data.objects['Varangian_Core_one_hand_axe_Weapon']
scab=bpy.data.objects['Varangian climbing sword leather scabbard']
susp=bpy.data.objects['Varangian climbing scabbard belt suspension']
carrier=scab.matrix_world.copy()
print('AXE_BOUNDS',[[min(v.co[i] for v in axe.data.vertices),max(v.co[i] for v in axe.data.vertices)] for i in range(3)],flush=True)
# The approved left-hip sheath already defines a cloak opening and belt anchor.
# Keep its suspension. Hang the axe by the neck beneath its head, haft down.
world=carrier@Matrix.Rotation(math.pi,4,'Y')
fit=json.loads((S/'fit_parameters_refined.json').read_text())
outward=fit['outward_m'];assert 0<=outward<=.08
world.translation=carrier@Vector((0,outward,.03))-world.to_3x3()@Vector((0,0,.47))
def bind(o,world):
    o.animation_data_clear();o.parent=rig;o.parent_type='BONE';o.parent_bone='pelvis'
    o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update();o.matrix_world=world;bpy.context.view_layer.update()
bind(axe,world)
axe.hide_render=False;axe.hide_viewport=False;axe.hide_set(False)
for n in ['Varangian_Core_sword_shield_Weapon','Varangian climbing sword leather scabbard']:
    bpy.data.objects[n].hide_render=True
# Small editable rectangular leather band, following the actual haft section.
# It is intentionally in contact with the haft; body/cloth contact checked separately.
v=[];faces=[]
for z in (.453,.485):
    for x,y in [(-.029,-.031),(.029,-.031),(.029,.031),(-.029,.031)]:v.append((x,y,z))
for i in range(4):faces.append((i,(i+1)%4,(i+1)%4+4,i+4))
# Bridge the added loop to the actual outward edge of the existing belt suspension.
sp=sorted([world.inverted()@susp.matrix_world@p.co for p in susp.data.vertices],key=lambda p:p.y)
start=sum(sp[-4:],Vector())/4;end=Vector((0,-.029,.47))
axis=(end-start).normalized();width=axis.cross(Vector((0,0,1))).normalized()*.015
thick=axis.cross(width).normalized()*.003
base=len(v)
for center in (start,end):
    for u,w in [(-1,-1),(1,-1),(1,1),(-1,1)]:v.append(tuple(center+width*u+thick*w))
for i in range(4):faces.append((base+i,base+(i+1)%4,base+(i+1)%4+4,base+i+4))
mesh=bpy.data.meshes.new('Axe belt loop editable band');mesh.from_pydata(v,[],faces);mesh.update()
mesh.materials.append(susp.data.materials[0])
loop=bpy.data.objects.new('Varangian climbing axe leather belt loop',mesh);sc.collection.objects.link(loop)
loop.parent=axe;loop.matrix_parent_inverse=Matrix.Identity(4);loop.matrix_basis=Matrix.Identity(4)
solid=loop.modifiers.new('Leather band thickness','SOLIDIFY');solid.thickness=.004
bpy.data.objects['Ground'].hide_render=True
sc.frame_start=0;sc.frame_end=144;sc.render.fps=30;sc.render.fps_base=1
sc.frame_set(0);bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
candidate=S/'candidate.blend';assert not candidate.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
record('manifest.json',dict(state='PROPOSED_CHECKS_PENDING',source=str(SOURCE),source_sha256=SOURCE_SHA,
 candidate=str(candidate),candidate_sha256=sha(candidate),frames=[0,144],fps=30,
 axe=axe.name,loop=loop.name,suspension=susp.name,axe_mount_basis=[list(r) for r in axe.matrix_basis],outward_fit_m=outward,
 suspension_bridge_start_axe_local=list(start),suspension_bridge_end_axe_local=list(end),
 allowed=['Sword/scabbard hidden; existing axe rigidly belt mounted; new leather loop; original suspension retained.','Restore20 left digit bases and212 visibility-mask vertices from the approved normal-hand source.'],
 protected=['Original rest rig,45 unchanged R25 bones including both wrists/arms,20 original right finger bases; current20 normal left finger bases; outfit/materials, original connected R25 cloak replay, back shield, ladder and root ascent.'],
 source_resolution=str(SOURCE.resolve()),author_review='pending',deployment='None'))
print('AXE_CLIMB_CANDIDATE_SAVED',sha(candidate),flush=True)
