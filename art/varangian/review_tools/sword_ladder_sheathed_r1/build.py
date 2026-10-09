"""Isolated correction: current climb, both donor hands, actual sword in fitted belt scabbard."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
old=ROOT/'art/varangian/review/sword_remaining_overnight_r1/climb_r3'
prior=json.loads((old/'manifest.json').read_text());source=old/prior['candidate']
assert sha(source)==prior['candidate_sha256']
srcpath=ROOT/'art/varangian/review/danish_ladder_climb_r2/vanguard_climb.json'
src=json.loads(srcpath.read_text());assert sha(src['source'])==src['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
chain={'clavicle_r','upperarm_r','lowerarm_r','hand_r'}
keys={};previous={};baseline={};finger_basis={}
def key(path,values,f):
    for i,v in enumerate(values):keys.setdefault((path,i),[]).extend([float(f),float(v)])
for f in range(145):
    sc.frame_set(f);bpy.context.view_layer.update()
    baseline[f]={b.name:[list(x) for x in b.matrix] for b in rig.pose.bones if b.name not in chain}
    for b in rig.pose.bones:
        loc,q,scale=b.matrix_basis.decompose()
        if b.name in chain:
            q=Quaternion(src['frames'][f*2]['local'][b.name]['q']);q.normalize()
        if b.name in previous and q.dot(previous[b.name])<0:q.negate()
        previous[b.name]=q.copy()
        if f==0 and b.name.startswith(('index','middle','pinky','ring','thumb')):finger_basis[b.name]=[list(x) for x in b.matrix_basis]
        key(f'pose.bones["{b.name}"].location',loc,f)
        key(f'pose.bones["{b.name}"].rotation_quaternion',q,f)
        key(f'pose.bones["{b.name}"].scale',scale,f)
sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
action=ac.write_keys('Varangian four-limb sheathed sword climb R1',rig,keys);ac.play(rig,action)
sc.frame_set(0);bpy.context.view_layer.update()
donor=src['source'];donor_rig='Vanguard_R73_Original_Motion_Review_Rig'
with bpy.data.libraries.load(donor,link=False) as (a,b):b.objects=['Vanguard_Belt_Scabbard','Vanguard_r5_Scabbard_Suspension',donor_rig]
scab,susp,dr=b.objects
for o in b.objects:sc.collection.objects.link(o)
sc.frame_set(0);bpy.context.view_layer.update()
assert all(max(abs(x-y) for a,c in zip(rig.data.bones[n].matrix_local,dr.data.bones[n].matrix_local) for x,y in zip(a,c))<1e-6 for n in rig.data.bones.keys())
carrier=(dr.matrix_world@dr.pose.bones['pelvis'].matrix).inverted()@scab.matrix_world
scab.name='Varangian climbing sword leather scabbard';susp.name='Varangian climbing scabbard belt suspension'
# Fit only NEW donor geometry; original sword is unchanged. Its blade is wide along local Y.
mouth=.0775;end=.904;donor_mouth=.0945;donor_end=.8436
stretch=(end-mouth)/(donor_end-donor_mouth)
for o in (scab,susp):
    o.data=o.data.copy()
    for v in o.data.vertices:
        v.co.x*=1.4;v.co.z=mouth+(v.co.z-donor_mouth)*stretch
    o.animation_data_clear();o.parent=None;o.hide_render=False;o.hide_set(False)
    for m in list(o.modifiers):o.modifiers.remove(m)
weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];weapon.animation_data_clear()
world=(rig.matrix_world@rig.pose.bones['pelvis'].matrix)@carrier
def bind(o,m):
    o.parent=rig;o.parent_type='BONE';o.parent_bone='pelvis';o.matrix_parent_inverse=Matrix.Identity(4)
    o.matrix_basis=Matrix.Identity(4);bpy.context.view_layer.update();o.matrix_world=m;bpy.context.view_layer.update()
    assert max(abs(x-y) for a,b in zip(o.matrix_world,m) for x,y in zip(a,b))<1e-5
for o in (scab,susp):bind(o,world)
bind(weapon,world@Matrix.Rotation(math.pi/2,4,'Z'))
bpy.data.objects.remove(dr,do_unlink=True)
sc.frame_start=0;sc.frame_end=144;sc.render.fps=30
max_unchanged=0;max_right=0;max_finger=0;root=[]
for f in range(145):
    sc.frame_set(f);bpy.context.view_layer.update()
    for bone in rig.pose.bones:
        if bone.name not in chain and bone.name not in finger_basis:
            max_unchanged=max(max_unchanged,max(abs(x-y) for a,b in zip(bone.matrix,baseline[f][bone.name]) for x,y in zip(a,b)))
        if bone.name in chain:
            max_right=max(max_right,(bone.matrix.translation-Matrix(src['frames'][f*2]['armature'][bone.name]).translation).length)
        if bone.name in finger_basis:
            max_finger=max(max_finger,max(abs(x-y) for a,b in zip(bone.matrix_basis,finger_basis[bone.name]) for x,y in zip(a,b)))
    root.append(list(rig.matrix_world@rig.pose.bones['root'].head))
assert max_unchanged<1e-5 and max_right<1e-4 and max_finger<1e-5,(max_unchanged,max_right,max_finger)
bpy.data.objects['Ground'].hide_render=True
sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0
candidate=OUT/'Varangian_Sword_Four_Limb_Climb_R1.blend'
assert not candidate.exists(),'Preserve candidates; use new revision folder for repair'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=False)
record('transfer_checks.json',dict(candidate_sha256=sha(candidate),non_right_body_matrix_max_error=max_unchanged,right_donor_head_position_max_error_m=max_right,original_40_finger_basis_max_error=max_finger,root_world_samples=root,root_ascent_m=root[-1][2]-root[0][2],source_rest_match=True,both_hands_from_donor=True,scabbard_local_mouth=mouth,scabbard_local_end=end,sheath_width_stretch=1.4,sheath_length_stretch=stretch,gear_bone='pelvis'))
record('manifest.json',dict(source=str(source),source_sha256=sha(source),appearance_source=str(GUARD),appearance_sha256=GUARD_SHA,candidate=candidate.name,candidate_sha256=sha(candidate),frames=[0,144],fps=30,method='Both hands and both legs use Vanguard R94 climb. Original sword sheathed at left side in fitted donor scabbard, attached to pelvis. Other current body motion, shield mount and fingers retained.',donor=donor,donor_sha256=src['source_sha256'],donor_action=src['action'],sample_json_sha256=sha(srcpath),ground_shadow=False,preview_only_ladder='Overnight ladder preview only',cloth='Inherited R3 frozen cloth; previous torso/shield contacts and pinned velocity residual remain unresolved. No new physical solve.',state='PROPOSED',author_review='pending',game_installed=False))
print('BUILT',candidate,flush=True)
