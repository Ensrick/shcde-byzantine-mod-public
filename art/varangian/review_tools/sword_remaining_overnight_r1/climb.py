"""Original 65-bone sword appearance; climb checkpoint drives left arm and legs."""
import bpy,sys,math,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
from mathutils import Matrix,Vector,Quaternion
assert ACTION=='climb' and sha(GUARD)==GUARD_SHA
srcpath=ROOT/'art/varangian/review/danish_ladder_climb_r2/vanguard_climb.json'
src=json.loads(srcpath.read_text(encoding='utf-8'))
assert sha(src['source'])==src['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(GUARD),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height']
turn.animation_data_clear();turn.rotation_euler.z=0;sc.frame_set(25);bpy.context.view_layer.update()
order=sorted(rig.pose.bones,key=lambda b:len(b.parent_recursive));assert len(order)==65
basis={b.name:b.matrix_basis.copy() for b in order}
weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon']
carrier=weapon
while carrier and carrier!=rig:
    # R7 contains blade/socket strike-orientation curves independent of the rig.
    # Freeze their exact guard transforms before changing the action.
    carrier.animation_data_clear();carrier=carrier.parent
fingers=[n for n in basis if n.startswith(('index','middle','pinky','ring','thumb'))];assert len(fingers)==40
source_chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
source_hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix
source_weapon=weapon.matrix_world.copy()
source_clasps={n:bpy.data.objects[n].matrix_world.copy() for n in ('Chest clasp disk','Chest clasp inset','Chest clasp boss')}
# Read the original frozen guard cloth before changing the rig.
cloth=[];neck=rig.matrix_world@rig.pose.bones['neck_01'].head
for o in sc.objects:
    if not o.name.startswith('Horizontal Drive R7 cloak | ') or o.hide_render:continue
    solid=next(m for m in o.modifiers if m.type=='SOLIDIFY');solid.show_viewport=False;bpy.context.view_layer.update()
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();points=[o.matrix_world@v.co for v in me.vertices];ev.to_mesh_clear();solid.show_viewport=True
    if 'Shoulder wrap' in o.name:pins=[i for i,p in enumerate(points) if Vector((p.x-neck.x,p.y-neck.y,0)).length<.15 and p.z>neck.z-.14]
    else:pins=[i for i,p in enumerate(points) if p.z>max(v.z for v in points)-.035]
    assert 8<len(pins)<len(points)*.5
    cloth.append(dict(name=o.name,points=[list(p) for p in points],pins=pins))
assert len(cloth)==2
rig.animation_data_clear()
lean=bpy.data.objects.new('Overnight ladder lean 30 degrees',None);sc.collection.objects.link(lean);lean.parent=turn;lean.matrix_parent_inverse=Matrix.Identity(4);lean.matrix_basis=Matrix(src['lean_basis'])
rig.parent=lean;rig.matrix_parent_inverse=Matrix.Identity(4);rig.matrix_basis=Matrix.Identity(4)
with bpy.data.libraries.load(src['source'],link=False) as (a,b):b.objects=['R93_Ladder_Guide']
ladder=b.objects[0];sc.collection.objects.link(ladder);ladder.name='Overnight ladder preview only';ladder.parent=lean;ladder.matrix_parent_inverse=Matrix.Identity(4);ladder.matrix_basis=Matrix(src['guide_basis']);ladder.hide_render=False;ladder['preview_only']=True
protected=set(fingers+['clavicle_r','upperarm_r','lowerarm_r','hand_r'])
rest_errors={b.name:max(abs(x-y) for a,c in zip(b.bone.matrix_local,Matrix(src['rest'][b.name])) for x,y in zip(a,c)) for b in order}
assert max(rest_errors.values())<1e-6
assert all((b.parent.name if b.parent else None)==src['parents'][b.name] for b in order)
keys={};prev={};position_errors=[];rotation_errors=[]
first=Matrix(src['frames'][0]['armature']['root']).translation
last=Matrix(src['frames'][-1]['armature']['root']).translation
travel=last-first;assert travel.z>.2, list(travel)
def key(path,val,f):
    for i,v in enumerate(val):keys.setdefault((path,i),[]).extend([float(f),float(v)])
for f in range(433):
    repeat=min(f//144,2);phase=f-repeat*144;row=src['frames'][phase*2]
    for bone in order:
        n=bone.name
        if n in protected:
            bone.matrix_basis=basis[n].copy()
        else:
            p=row['local'][n];q=Quaternion(p['q']);q.normalize()
            if n in prev and q.dot(prev[n])<0:q.negate()
            bone.rotation_mode='QUATERNION';bone.rotation_quaternion=q;bone.scale=(1,1,1)
            bone.location=Vector(p['loc'])+(travel*repeat if n=='root' else Vector()) if n in ('root','pelvis') else basis[n].to_translation()
        if n in protected:
            loc,q,s=basis[n].decompose();q.normalize()
        else:loc=Vector(p['loc'])+(travel*repeat if n=='root' else Vector()) if n in ('root','pelvis') else basis[n].to_translation();s=Vector((1,1,1))
        if n in prev and q.dot(prev[n])<0:q.negate()
        prev[n]=q.copy()
        assert all(math.isfinite(x) for x in (*loc,*q,*s)),(f,n)
        key(f'pose.bones["{n}"].rotation_quaternion',q,f);key(f'pose.bones["{n}"].location',loc,f);key(f'pose.bones["{n}"].scale',s,f)
sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
action=ac.write_keys('Varangian Sword Ladder Overnight R1',rig,keys);ac.play(rig,action)
for f in range(145):
    sc.frame_set(f);bpy.context.view_layer.update()
    for b in order:
        assert all(math.isfinite(v) for a in b.matrix for v in a),(f,b.name)
        if b.name in protected:continue
        target=Matrix(src['frames'][f*2]['armature'][b.name]);position_errors.append((b.matrix.translation-target.translation).length)
        angle=math.degrees(b.matrix.to_quaternion().rotation_difference(target.to_quaternion()).angle);rotation_errors.append(min(angle,360-angle))
record('transfer_checks.json',dict(rest_max_difference=max(rest_errors.values()),parents_identical=True,finite_full_cycle=True,max_position_error_m=max(position_errors),max_rotation_error_deg=max(rotation_errors),protected_bones=sorted(protected)))
assert max(rotation_errors)<1,'Direct donor locals did not reproduce donor rotations'
sc.frame_start=0;sc.frame_end=432;sc.render.fps=30;sc.frame_set(0);bpy.context.view_layer.update()
def bind_guard(o,bone,world):
    o.animation_data_clear();o.parent=rig;o.parent_type='BONE';o.parent_bone=bone;o.matrix_parent_inverse=Matrix.Identity(4)
    bpy.context.view_layer.update()
    o.matrix_world=world;bpy.context.view_layer.update()
    assert max(abs(x-y) for a,b in zip(o.matrix_world,world) for x,y in zip(a,b))<1e-5,('Bone parent world assignment',o.name)
bind_guard(weapon,'hand_r',(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@source_hand.inverted()@source_weapon)
for n,old in source_clasps.items():bind_guard(bpy.data.objects[n],'spine_03',(rig.matrix_world@rig.pose.bones['spine_03'].matrix)@source_chest.inverted()@old)
# Mount the same shield behind the torso. Mesh principal axes retain its exact dimensions.
shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];shield.animation_data_clear()
import numpy as np
co=np.array([list(v.co) for v in shield.data.vertices]);center=co.mean(axis=0);val,axes=np.linalg.eigh(np.cov(co.T));normal=Vector(axes[:,0]);up=Vector(axes[:,2]);right=up.cross(normal).normalized()
local=Matrix(((right.x,up.x,normal.x),(right.y,up.y,normal.y),(right.z,up.z,normal.z)))
target=Matrix(((-1,0,0),(0,0,1),(0,1,0)));rot=target@local.transposed()
chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
bodyrot=chest.to_quaternion().to_matrix()@rig.data.bones['spine_03'].matrix_local.to_quaternion().to_matrix().transposed()
world_rot=bodyrot@rot
world_scale=shield.matrix_world.to_scale();world=world_rot.to_4x4()@Matrix.Diagonal((*world_scale,1))
world.translation=chest.translation+bodyrot@Vector((0,.22,.08))-world.to_3x3()@Vector(center)
bind_guard(shield,'spine_03',world)
transport=(rig.matrix_world@rig.pose.bones['spine_03'].matrix)@source_chest.inverted()
record('climb_setup.json',dict(source_cloth=cloth,guard_transport=[list(r) for r in transport],travel_armature=list(travel),travel_world=list(rig.matrix_world.to_3x3()@travel),donor=src['source'],donor_sha256=src['source_sha256'],donor_action=src['action'],sample_json_sha256=sha(srcpath),protected_bones=sorted(protected),max_transfer_position_m=max(position_errors),max_transfer_rotation_deg=max(rotation_errors),limits='Donor is an existing climb checkpoint, not independent human proof. Right carry, shield placement and actual contacts require inspection. Original bones, scales and fingers retained.'))
for o in sc.objects:
    if o.name=='Ground':o.hide_render=True
finish(GUARD,GUARD_SHA,144,'Vanguard R94 climb orientations on original skeleton, right-arm guard carry and shield on back; three cycles authored for fresh cloth settling',dict(body_candidate=f'Varangian_Sword_Climb_Overnight_R1.blend',cloth='pending',preview_only_ladder=ladder.name,ground_shadow=False))
