"""Original 65-bone sword appearance; climb checkpoint drives left arm and legs."""
import bpy,sys,math,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
from mathutils import Matrix,Vector
assert ACTION=='climb' and sha(GUARD)==GUARD_SHA
srcpath=ROOT/'art/varangian/review/danish_ladder_climb_r2/vanguard_climb.json'
src=json.loads(srcpath.read_text(encoding='utf-8'))
assert sha(src['source'])==src['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(GUARD),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height']
turn.animation_data_clear();turn.rotation_euler.z=0;sc.frame_set(25);bpy.context.view_layer.update()
order=sorted(rig.pose.bones,key=lambda b:len(b.parent_recursive));assert len(order)==65
basis={b.name:b.matrix_basis.copy() for b in order}
fingers=[n for n in basis if n.startswith(('index','middle','pinky','ring','thumb'))];assert len(fingers)==40
source_chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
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
keys={};prev={};position_errors=[];rotation_errors=[]
first=Matrix(src['frames'][0]['armature']['root']).translation
last=Matrix(src['frames'][-1]['armature']['root']).translation
travel=last-first;assert travel.z>.2, list(travel)
def key(path,val,f):
    for i,v in enumerate(val):keys.setdefault((path,i),[]).extend([float(f),float(v)])
for f in range(433):
    repeat=min(f//144,2);phase=f-repeat*144;row=src['frames'][phase*2];desired={};actual={}
    for bone in order:
        n=bone.name
        if n in protected:
            bone.matrix_basis=basis[n].copy()
        else:
            target=Matrix(row['armature'][n])
            if n=='root':target.translation+=travel*repeat
            parent=actual.get(bone.parent.name) if bone.parent else None
            kw=dict(parent_matrix=parent,parent_matrix_local=bone.parent.bone.matrix_local) if bone.parent else {}
            local=bone.bone.convert_local_to_pose(target,bone.bone.matrix_local,invert=True,**kw)
            loc,q,_=local.decompose();q.make_compatible(prev.get(n,q));prev[n]=q.copy()
            # Original bone scales and non-root translations are invariant.
            bone.rotation_mode='QUATERNION';bone.rotation_quaternion=q;bone.scale=(1,1,1);bone.location=loc if n in ('root','pelvis') else basis[n].to_translation()
        parent=actual.get(bone.parent.name) if bone.parent else None
        kw=dict(parent_matrix=parent,parent_matrix_local=bone.parent.bone.matrix_local) if bone.parent else {}
        # RNA matrix_basis can lag component assignments until depsgraph refresh.
        # The parent matrix must use the just-authored transform, not the previous frame.
        authored=basis[n] if n in protected else Matrix.LocRotScale(bone.location,bone.rotation_quaternion,bone.scale)
        actual[n]=bone.bone.convert_local_to_pose(authored,bone.bone.matrix_local,**kw)
        q=bone.rotation_quaternion.copy();q.make_compatible(prev.get(n,q));prev[n]=q.copy()
        key(f'pose.bones["{n}"].rotation_quaternion',q,f);key(f'pose.bones["{n}"].location',bone.location,f);key(f'pose.bones["{n}"].scale',bone.scale,f)
        if n not in protected and repeat==0:
            target=Matrix(row['armature'][n]);position_errors.append((actual[n].translation-target.translation).length);rotation_errors.append(math.degrees(actual[n].to_quaternion().rotation_difference(target.to_quaternion()).angle))
sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
action=ac.write_keys('Varangian Sword Ladder Overnight R1',rig,keys);ac.play(rig,action)
sc.frame_start=0;sc.frame_end=432;sc.render.fps=30;sc.frame_set(0);bpy.context.view_layer.update()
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
shield.parent=rig;shield.parent_type='BONE';shield.parent_bone='spine_03';shield.matrix_parent_inverse=Matrix.Identity(4);shield.matrix_world=world;bpy.context.view_layer.update()
transport=(rig.matrix_world@rig.pose.bones['spine_03'].matrix)@source_chest.inverted()
record('climb_setup.json',dict(source_cloth=cloth,guard_transport=[list(r) for r in transport],travel_armature=list(travel),travel_world=list(rig.matrix_world.to_3x3()@travel),donor=src['source'],donor_sha256=src['source_sha256'],donor_action=src['action'],sample_json_sha256=sha(srcpath),protected_bones=sorted(protected),max_transfer_position_m=max(position_errors),max_transfer_rotation_deg=max(rotation_errors),limits='Donor is an existing climb checkpoint, not independent human proof. Right carry, shield placement and actual contacts require inspection. Original bones, scales and fingers retained.'))
for o in sc.objects:
    if o.name=='Ground':o.hide_render=True
finish(GUARD,GUARD_SHA,144,'Vanguard R94 climb orientations on original skeleton, right-arm guard carry and shield on back; three cycles authored for fresh cloth settling',dict(body_candidate=f'Varangian_Sword_Climb_Overnight_R1.blend',cloth='pending',preview_only_ladder=ladder.name,ground_shadow=False))
