"""Reference-guided finite horse transfers with explicit supported prop handoffs."""
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'shield_pennant_r18'))
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from common import select, sha
import fit

SOURCE_SHA = 'e7a82193ef3f1b672d7eb912bbe6211fdd5f874dfb33cee06212c5700e830f9e'
LOOK = dict(cross='templar', pattern='team_on_white', shield='cataphract_kite_no_boss',
            coat='Bay', finish='gold', ornaments=True)
N = 144


def curve(keys, frame):
    """Monotone Hermite interpolation; constant contacts stay truly constant."""
    xs = [k[0] for k in keys]
    ys = np.array([k[1] for k in keys], dtype=float)
    if frame <= xs[0]:
        return ys[0]
    if frame >= xs[-1]:
        return ys[-1]
    slopes = np.diff(ys, axis=0) / np.diff(xs).reshape((-1,) + (1,) * (ys.ndim - 1))
    tangents = np.zeros_like(ys)
    for i in range(1, len(keys) - 1):
        a, b = slopes[i - 1], slopes[i]
        same = a * b > 0
        tangents[i] = np.where(same, 2 * a * b / np.where(same, a + b, 1), 0)
    i = next(i for i in range(len(xs) - 1) if xs[i] <= frame < xs[i + 1])
    h = xs[i + 1] - xs[i]
    t = (frame - xs[i]) / h
    return ((2*t**3-3*t*t+1)*ys[i] + (t**3-2*t*t+t)*h*tangents[i]
            + (-2*t**3+3*t*t)*ys[i+1] + (t**3-t*t)*h*tangents[i+1])


def point(keys, frame):
    return Vector(curve(keys, frame))


def smooth(a, b, frame):
    t = max(0, min(1, (frame-a)/(b-a)))
    return t*t*(3-2*t)


def arm_guide_arc(rig, side, target, first, second, amount, previous_angle):
    """Rotate the elbow pole around its circle; linear poles can cross its axis."""
    upper,lower=[rig.pose.bones['mixamorig:'+side+n] for n in ('Arm','ForeArm')]
    a=fit.position(rig,upper)
    delta=target-a
    distance=delta.length
    axis=delta.normalized()
    lengths=[(fit.position(rig,b,True)-fit.position(rig,b)).length for b in (upper,lower)]
    center=a+axis*((lengths[0]**2-lengths[1]**2+distance**2)/(2*distance))
    poles=[]
    for guide in (first,second):
        pole=guide-center
        pole-=axis*pole.dot(axis)
        assert pole.length>1e-5
        poles.append(pole.normalized())
    angle=math.atan2(axis.dot(poles[0].cross(poles[1])),poles[0].dot(poles[1]))
    if previous_angle is not None:
        angle+=round((previous_angle-angle)/(2*math.pi))*2*math.pi
    return center+Quaternion(axis,angle*amount)@poles[0],angle


def copy_object(obj, name):
    new = obj.copy()
    new.name = name
    if obj.type == 'MESH':
        new.data = obj.data.copy()
    bpy.context.scene.collection.objects.link(new)
    new.animation_data_clear()
    new.hide_render = False
    new.hide_viewport = False
    new.hide_set(False)
    return new


def detached_copy(obj, name):
    matrix = obj.matrix_world.copy()
    new = copy_object(obj, name)
    new.parent = None
    new.matrix_world = matrix
    return new


def key_object(obj, matrix, frame):
    obj.matrix_world = matrix
    obj.keyframe_insert('location', frame=frame)
    obj.keyframe_insert('rotation_quaternion', frame=frame)
    obj.keyframe_insert('scale', frame=frame)


def linear_keys():
    for action in bpy.data.actions:
        if not action.name.startswith('R21'):
            continue
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for k in fc.keyframe_points:
                            k.interpolation = 'LINEAR'


def main(source, out):
    assert sha(source) == SOURCE_SHA
    out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene = bpy.context.scene
    for obj in scene.objects:
        obj.hide_viewport = False
        obj.hide_set(False)
    select(scene, LOOK)
    rig = bpy.data.objects['Templar']
    assert not rig.animation_data or not rig.animation_data.action
    base = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    world = {b.name: fit.world(rig, b).copy() for b in rig.pose.bones}
    hip0 = world['mixamorig:Hips'].translation.copy()
    feet = {s: world['mixamorig:'+s+'Foot'].to_quaternion() for s in ('Left', 'Right')}
    flat = {s: (rig.matrix_world @ rig.data.bones['mixamorig:'+s+'Foot'].matrix_local).to_quaternion()
            for s in ('Left', 'Right')}
    hand0 = {s: world['mixamorig:'+s+'Hand'].to_quaternion() for s in ('Left', 'Right')}
    bank = json.loads(scene['r12_bank'])
    extra = json.loads(scene['r18_bank'])
    receipt = dict(state='PROPOSED', source_sha256=sha(source), fps=24, frames=[1, N],
                   reference='WSU Beginning Horsemanship pp37-38 figures43-46, inspected diagrams; no donor clip',
                   appearance=LOOK, choreography='Left-stirrup ascent, right leg over croup, seat, shield, lance; supported reverse dismount',
                   limitations=['Custom kinematics, not motion capture or dynamic balance',
                                'Initial fitted garment binding, not native cloth simulation',
                                'Inherited upper-mail/tunic contacts not certified',
                                'No game timing/transition or sprite acceptance'])

    # Existing longsword data is retained; only its mounting frame is fitted.
    short = bpy.data.objects['Hospitaller sheath | one-handed short']
    short.hide_render = True
    sheath = detached_copy(bpy.data.objects['Scabbard'], 'R21 | sheathed longsword carrier')
    sheath.matrix_world = Matrix.LocRotScale(Vector((.39, .17, 1.80)),
        Quaternion((1,0,0), math.radians(6)), Vector((.4,.4,.4)))
    fit.parent_keep(sheath, rig, 'mixamorig:Hips')
    fit.update()
    mouth_z = max(v.co.z for v in sheath.data.vertices)
    blade_top = max(v.co.y for v in bpy.data.objects['SwordBlade_low'].data.vertices)
    blade_bottom = min(v.co.y for v in bpy.data.objects['SwordBlade_low'].data.vertices)
    # Local +Y points toward the sword hilt, local -Y toward its point.
    sword_basis = Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
    sword_scale = .0504
    weapon_local = Matrix.Translation((0,0,mouth_z-blade_top*sword_scale)) @ sword_basis @ Matrix.Diagonal((sword_scale,)*3+(1,))
    sword_parts = []
    for name in ('SwordBlade_low','SwordGrip_low','SwordGuard_low','SwordPommel_low'):
        original = bpy.data.objects[name]
        new = detached_copy(original, 'R21 | sheathed '+name)
        new.parent = sheath
        new.matrix_parent_inverse = Matrix.Identity(4)
        new.matrix_basis = weapon_local
        sword_parts.append(new.name)
    receipt['sword'] = dict(parts=sword_parts, blade_length_m=(blade_top-blade_bottom)*sword_scale*.4,
                           sheath_length_m=(mouth_z-min(v.co.z for v in sheath.data.vertices))*.4,
                           mouth_world=list(sheath.matrix_world @ Vector((0,0,mouth_z))))

    # Rebind the existing frozen cloth to the actual rider, retaining its UVs.
    garments = []
    for role in ('Hospitaller R11 | shoulder mantle','Hospitaller R11 | back cape'):
        obj = bpy.data.objects[bank['copies'][role]]
        points = [obj.matrix_world @ v.co for v in obj.data.vertices]
        attribute=obj.data.attributes.new(name='R21 approved cloth coordinates',type='FLOAT_VECTOR',domain='POINT')
        for entry,vertex in zip(attribute.data,obj.data.vertices):
            entry.vector=vertex.co
        replacements={}
        for pattern,objects in bank['patterns'].items():
            if obj.name not in objects:
                continue
            for slot,name in objects[obj.name].items():
                if name not in replacements:
                    original=bpy.data.materials[name]
                    material=original.copy()
                    material.name='R21 fabric coordinates | '+name
                    material.use_fake_user=True
                    nodes,links=material.node_tree.nodes,material.node_tree.links
                    coord=nodes.new('ShaderNodeAttribute')
                    coord.attribute_name=attribute.name
                    for link in list(links):
                        if link.from_node.type=='TEX_COORD' and link.from_socket.name=='Object':
                            links.new(coord.outputs['Vector'],link.to_socket)
                    replacements[name]=material.name
                objects[obj.name][slot]=replacements[name]
        for slot in obj.material_slots:
            slot.material=bpy.data.materials[replacements[slot.material.name]]
        obj.parent = None
        obj.matrix_world = Matrix.Identity(4)
        obj.vertex_groups.clear()
        for name in ('mixamorig:Spine2','mixamorig:LeftArm','mixamorig:RightArm'):
            obj.vertex_groups.new(name=name)
        for v,p in zip(obj.data.vertices,points):
            sleeve = .35*max(0,min(1,(abs(p.x)-.22)/.27)) if 'mantle' in role else 0
            side = 'Left' if p.x>0 else 'Right'
            weights = [('mixamorig:Spine2',1-sleeve),('mixamorig:'+side+'Arm',sleeve)]
            matrix = Matrix(np.sum([np.array(rig.matrix_world @ rig.pose.bones[n].matrix
                @ rig.data.bones[n].matrix_local.inverted() @ rig.matrix_world.inverted())*w for n,w in weights],axis=0).tolist())
            v.co = matrix.inverted() @ p
            for name,w in weights:
                if w:
                    obj.vertex_groups[name].add([v.index],w,'REPLACE')
        modifier = obj.modifiers.new('R21 initial motion binding, not cloth physics', 'ARMATURE')
        modifier.object = rig
        obj.data.update()
        garments.append(obj.name)
    fit.update()
    scene['r12_bank']=json.dumps(bank)
    receipt['garment_binding'] = garments

    # World-space copies allow a stored prop to stay on the horse while the rider moves.
    assemblies = {}
    for shape, board_name in bank['shields'].items():
        originals = [bpy.data.objects[board_name]] + [bpy.data.objects[n] for n in extra['straps'][shape]]
        assemblies[shape] = []
        for obj in originals:
            item = detached_copy(obj, 'R21 transfer | '+obj.name)
            item.rotation_mode = 'QUATERNION'
            item.hide_render = shape != LOOK['shield']
            parent_world = world[obj.parent_bone]
            assemblies[shape].append((item, obj.parent_bone, parent_world.inverted() @ obj.matrix_world))
            obj.hide_render = True
    lance = []
    for name in ('Mounted lance shaft','Mounted lance steel leaf',bank['copies']['Mounted lance R11 | swallowtail pennon']):
        obj = bpy.data.objects[name]
        item = detached_copy(obj, 'R21 transfer | '+name)
        item.rotation_mode = 'QUATERNION'
        lance.append((item,world['mixamorig:RightHand'].inverted() @ obj.matrix_world))
        obj.hide_render = True
    shaft = bpy.data.objects['Mounted lance shaft']
    vertices = [shaft.matrix_world @ v.co for v in shaft.data.vertices]
    low = sum(sorted(vertices,key=lambda p:p.z)[:16],Vector())/16
    high = sum(sorted(vertices,key=lambda p:p.z)[16:],Vector())/16
    lance_axis = (high-low).normalized()
    body=bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
    skin,_,regions=fit.body_regions(body)
    original_body=body
    held=original_body.data.shape_keys
    assert held and held.use_relative and len(held.key_blocks)==2
    assert held.key_blocks[1].name=='R17 | preserve approved seated cloth' and held.key_blocks[1].value==1
    binding=[v.co.copy() for v in held.key_blocks[1].data]
    body=copy_object(original_body,'R21 | transfer body and dependent drape')
    assert body.data.shape_keys!=held
    body.shape_key_clear()
    for v,co in zip(body.data.vertices,binding):
        v.co=co
    original_body.hide_render=True
    bank['copies']['Hospitaller R11 | rider body']=body.name
    for objects in bank['patterns'].values():
        if original_body.name in objects:
            objects[body.name]=objects.pop(original_body.name)
    scene['r12_bank']=json.dumps(bank)
    receipt['dependent_body']=dict(source_object=original_body.name,candidate_object=body.name,
        frozen_source_shape='R17 | preserve approved seated cloth',original_preserved=True)
    cloth_ids=sorted(regions['mail_skirt']|regions['outer_skirt'])
    assert cloth_ids and not body.data.shape_keys
    body.shape_key_add(name='Basis')
    body.data.shape_keys.use_relative=False
    skin_bones=[b.name for b in rig.pose.bones]
    skin_index={n:i for i,n in enumerate(skin_bones)}
    weights=np.zeros((len(cloth_ids),len(skin_bones)))
    for row,index in enumerate(cloth_ids):
        for g in body.data.vertices[index].groups:
            name=body.vertex_groups[g.group].name
            if name in skin_index:
                weights[row,skin_index[name]]=g.weight
    assert np.all(weights.sum(1)>0)
    weights/=weights.sum(1,keepdims=True)
    coords=np.array([list(body.data.vertices[i].co)+[1] for i in cloth_ids])
    source_cloth=np.array([list(skin[i]) for i in cloth_ids])
    seam=np.clip((hip0.z-.18-source_cloth[:,2])/.18,0,1)
    rig_inverse=rig.matrix_world.inverted()
    skin_rest={n:rig.data.bones[n].matrix_local.inverted() @ rig_inverse @ body.matrix_world for n in skin_bones}
    hand_center=sum((skin[i] for i in regions['Right_hand']),Vector())/len(regions['Right_hand'])
    source_grip=low+lance_axis*(hand_center-low).dot(lance_axis)
    palm_local=world['mixamorig:RightHand'].inverted() @ source_grip
    parked_axis = Vector((-.06,0,1)).normalized()
    parked_low=Vector((-.64,-.40,.012))
    parked_rotation=lance_axis.rotation_difference(parked_axis)
    parked_hand_q=parked_rotation @ hand0['Right']
    pickup_distance=1.78
    lance_park = Matrix.Translation(parked_low) @ parked_rotation.to_matrix().to_4x4() @ Matrix.Translation(-low)
    parked = [lance_park @ obj.matrix_world for obj,_ in lance]
    receipt['lance_stow'] = dict(butt_world=list(parked_low),axis=list(parked_axis),
        original_grip_from_butt_m=(source_grip-low).length,palm_socket_local=list(palm_local),
        pickup_distance_from_butt_m=pickup_distance)

    hip_keys = [(1,(.91,.02,1.045)),(20,(.82,.10,1.04)),(34,(.79,.20,1.28)),
                (48,(.46,.08,1.80)),(59,(.26,.015,1.81)),(69,(.09,-.03,1.79)),
                (83,hip0),(96,(.07,-.30,1.72)),(101,(.07,-.30,1.72)),(107,hip0),(113,(-.26,-.055,1.62)),(125,(-.20,-.055,1.66)),(144,hip0)]
    yaw_keys = [(1,-90),(34,-90),(48,-70),(59,-35),(69,-10),(83,0),(144,0)]
    lean_keys = [(1,0),(20,8),(34,14),(48,18),(59,20),(69,13),(83,0),(96,25),(101,25),(107,0),(122,10),(144,0)]
    left_ankle = world['mixamorig:LeftFoot'].translation
    right_ankle = world['mixamorig:RightFoot'].translation
    left_keys = [(1,(.86,-.12,.12)),(12,(.82,-.13,.125)),(24,left_ankle),(83,left_ankle),(144,left_ankle)]
    right_keys = [(1,(.94,.19,.12)),(20,(.94,.19,.12)),(34,(.95,.23,.40)),(43,(.99,.29,.88)),
                  (50,(.89,.43,1.68)),(59,(.25,.56,1.99)),(66,(-.24,.47,1.82)),(83,right_ankle),(144,right_ankle)]
    # Wrist targets are distinct from contact centers inside the palm.
    left_support = Vector((.37,-.18,1.68))
    right_support = Vector((.31,.28,1.71))
    left_pick = Vector((.48,-.73,1.66))
    right_pick = parked_low+parked_axis*pickup_distance-parked_hand_q @ (palm_local*.4)
    left_hand_keys = [(1,(.76,-.19,1.32)),(24,left_support),(83,left_support),(96,left_pick),
                      (101,left_pick),(107,world['mixamorig:LeftHand'].translation),(144,world['mixamorig:LeftHand'].translation)]
    right_hand_keys = [(1,(.79,.27,1.25)),(24,right_support),(48,right_support),
                       (64,(.13,-.20,1.73)),(74,(.13,-.20,1.73)),
                       (89,(-.28,-.23,1.80)),(103,(-.28,-.23,1.80)),(113,right_pick),(125,(-.54,-.34,1.78)),
                       (144,world['mixamorig:RightHand'].translation)]
    stored_shields = None
    samples = []
    pole_angle=None
    def pose(frame):
        nonlocal pole_angle
        if frame<=100:
            pole_angle=None
        for b in rig.pose.bones:
            b.matrix_basis = base[b.name]
        yaw = Quaternion((0,0,1), math.radians(float(curve(yaw_keys, frame))))
        lean = math.radians(float(curve(lean_keys,frame)))
        hips = rig.pose.bones['mixamorig:Hips']
        hips.matrix = rig.matrix_world.inverted() @ Matrix.Translation(point(hip_keys,frame)) @ yaw.to_matrix().to_4x4() @ world[hips.name].to_quaternion().to_matrix().to_4x4() @ Matrix.Diagonal((.4,.4,.4,1))
        fit.update()
        for name,portion in (('Spine',.55),('Spine1',.30),('Spine2',.15)):
            b=rig.pose.bones['mixamorig:'+name]
            fit.set_rotation(rig,b,Quaternion(yaw @ Vector((1,0,0)),lean*portion) @ fit.world(rig,b).to_quaternion())
            right_lean=math.radians(float(curve([(1,0),(83,0),(96,12),(101,12),(107,0),(113,-20),(125,-16),(144,0)],frame)))
            fit.set_rotation(rig,b,Quaternion((0,1,0),right_lean*portion) @ fit.world(rig,b).to_quaternion())
        records = {}
        for side, keys in (('Left',left_keys),('Right',right_keys)):
            target = point(keys,frame)
            ground_guide = point(hip_keys,frame) + yaw @ Vector((.16 if side=='Left' else -.16,-.49,-.29))
            seat_guide = world['mixamorig:'+side+'Leg'].translation
            if side=='Left':
                guide=ground_guide.lerp(seat_guide,smooth(34,69,frame))
                guide.y+=.15*smooth(8,20,frame)*(1-smooth(34,69,frame))
            else:
                lift_guide=Vector((target.x,-.10,max(1.52,target.z+.15)))
                guide=ground_guide.lerp(lift_guide,smooth(35,50,frame)).lerp(seat_guide,smooth(65,83,frame))
            blend = smooth(12,24,frame) if side=='Left' else smooth(65,83,frame)
            q = (yaw @ flat[side]).slerp(feet[side],blend)
            try:
                records[side+' leg'] = fit.limb(rig,side,'leg',target,guide,foot_q=q)
            except AssertionError as exc:
                raise AssertionError((frame,side,'leg',list(target),str(exc))) from exc
            rig.pose.bones['mixamorig:'+side+'ToeBase'].rotation_quaternion = Quaternion().slerp(base['mixamorig:'+side+'ToeBase'].to_quaternion(),blend)
        for side,keys in (('Left',left_hand_keys),('Right',right_hand_keys)):
            shoulder=fit.position(rig,rig.pose.bones['mixamorig:'+side+'Arm'])
            target=point(keys,frame)
            if side=='Left' and frame>103:
                target.x+=float(point(hip_keys,frame).x)*1.4
            guide=shoulder + yaw @ Vector((.28 if side=='Left' else -.28,.00,-.34))
            if side=='Right':
                back_guide=Vector((max(.50,shoulder.x+.05),.27,shoulder.z-.3))
                outside_guide=shoulder+Vector((-.40,0,0))
                guide=back_guide.lerp(outside_guide,smooth(48,83,frame))
                if frame>100:
                    pickup_q=parked_hand_q.slerp(hand0['Right'],smooth(113,144,frame))
                    preferred=target-(pickup_q @ Vector((0,1,0)))*.308
                    guide,pole_angle=arm_guide_arc(rig,side,target,guide,preferred,
                        smooth(100,113,frame)*(1-smooth(132,144,frame)),pole_angle)
            elif frame<83:
                ascent_guide=Vector((shoulder.x+.16,shoulder.y-.08,shoulder.z-.30))
                guide=ascent_guide.lerp(guide,smooth(69,83,frame))
            recover_start=116 if side=='Left' else 132
            if frame>recover_start:
                guide=guide.lerp(world['mixamorig:'+side+'ForeArm'].translation,smooth(recover_start,144,frame))
            try:
                records[side+' arm']=fit.limb(rig,side,'arm',target,guide)
            except AssertionError as exc:
                raise AssertionError((frame,side,'arm',list(shoulder),list(target),(target-shoulder).length,str(exc))) from exc
            if side=='Left' and 83<frame<116:
                lower=rig.pose.bones['mixamorig:LeftForeArm']
                axis=(fit.position(rig,lower,True)-fit.position(rig,lower)).normalized()
                board_matrix=fit.world(rig,lower) @ assemblies[LOOK['shield']][0][2]
                normal=(board_matrix.to_3x3() @ Vector((0,-1,0))).normalized()
                current=(normal-axis*normal.dot(axis)).normalized()
                desired=(Vector((1,0,0))-axis*axis.x).normalized()
                angle=math.atan2(axis.dot(current.cross(desired)),current.dot(desired))
                amount=smooth(83,96,frame)*(1-smooth(101,116,frame))
                fit.set_rotation(rig,lower,Quaternion(axis,angle*amount) @ fit.world(rig,lower).to_quaternion())
                records[side+' arm']['forearm_roll_degrees']=math.degrees(angle*amount)
            if frame>=105 and side=='Left':
                b=rig.pose.bones['mixamorig:'+side+'Hand']
                w=smooth(105,144,frame)
                fit.set_rotation(rig,b,fit.world(rig,b).to_quaternion().slerp(hand0[side],w))
            if side=='Right' and frame>100:
                b=rig.pose.bones['mixamorig:RightHand']
                target_q=parked_hand_q.slerp(hand0['Right'],smooth(113,144,frame))
                fit.set_rotation(rig,b,fit.world(rig,b).to_quaternion().slerp(target_q,smooth(107,113,frame)))
        # Fingers open for support, close around the existing pickups.
        for b in rig.pose.bones:
            if 'Hand' in b.name and not b.name.endswith('Hand'):
                start,end=(91,101) if 'Left' in b.name else (113,125)
                b.rotation_quaternion = Quaternion().slerp(base[b.name].to_quaternion(),smooth(start,end,frame))
        fit.update()
        return records

    # Limb fitting only needs the armature graph, not expensive surface evaluation.
    for obj in scene.objects:
        if obj.type=='MESH':
            obj.hide_set(True)
            obj.hide_viewport=True
    # Stored shield pose is the exact pickup pose, so takeover cannot teleport.
    pose(101)
    stored_shields={shape:[fit.world(rig,rig.pose.bones[bone]) @ offset for _,bone,offset in assembly]
                    for shape,assembly in assemblies.items()}
    receipt['shield_stow']={shape:list(mats[0].translation) for shape,mats in stored_shields.items()}
    all_props=[o for assembly in assemblies.values() for o,_,_ in assembly]+[o for o,_ in lance]
    for obj in [rig]+all_props:
        obj.animation_data_clear()
    previous={}
    for frame in range(1,N+1):
        records=pose(frame)
        # A separate keyed drape removes the seated flare only during the ascent.
        transforms=np.array([rig.matrix_world @ rig.pose.bones[n].matrix @ skin_rest[n] for n in skin_bones])
        matrices=np.einsum('vb,bjk->vjk',weights,transforms)
        posed=np.einsum('vij,vj->vi',matrices,coords)[:,:3]
        yaw=Quaternion((0,0,1),math.radians(float(curve(yaw_keys,frame))))
        relative=source_cloth-np.array(hip0)
        relative[:,:2]*=np.array([.46,.34])
        hanging=relative @ np.array(yaw.to_matrix()).T+np.array(point(hip_keys,frame))
        amount=(1-smooth(43,69,frame))*seam[:,None]
        desired=posed+(hanging-posed)*amount
        fitted=np.einsum('vij,vj->vi',np.linalg.inv(matrices),np.column_stack((desired,np.ones(len(desired)))))[:,:3]
        key=body.shape_key_add(name=f'R21 drape {frame:03d}')
        key.interpolation='KEY_LINEAR'
        for index,co in zip(cloth_ids,fitted):
            key.data[index].co=co
        body.data.shape_keys.eval_time=key.frame
        body.data.shape_keys.keyframe_insert('eval_time',frame=frame)
        for b in rig.pose.bones:
            q=b.rotation_quaternion.copy()
            if b.name in previous and q.dot(previous[b.name])<0:
                q.negate()
                b.rotation_quaternion=q
            previous[b.name]=q.copy()
            b.keyframe_insert('location',frame=frame)
            b.keyframe_insert('rotation_quaternion',frame=frame)
        for shape,assembly in assemblies.items():
            for i,(obj,bone,offset) in enumerate(assembly):
                matrix=stored_shields[shape][i] if frame<=101 else fit.world(rig,rig.pose.bones[bone]) @ offset
                key_object(obj,matrix,frame)
        # A calibrated surface socket remains on the shaft throughout the pull.
        held_hand=fit.world(rig,rig.pose.bones['mixamorig:RightHand'])
        for i,(obj,offset) in enumerate(lance):
            if frame<=113:
                matrix=parked[i]
            elif frame<132:
                rotation=held_hand.to_quaternion() @ hand0['Right'].inverted()
                palm=held_hand @ palm_local
                slide=(pickup_distance-(source_grip-low).length)*(1-smooth(113,132,frame))
                transform=Matrix.Translation(palm) @ rotation.to_matrix().to_4x4() @ Matrix.Translation(-source_grip-lance_axis*slide)
                matrix=transform @ world['mixamorig:RightHand'] @ offset
            else:
                matrix=held_hand @ offset
            key_object(obj,matrix,frame)
        samples.append(dict(frame=frame,hip=list(point(hip_keys,frame)),limbs=records))
        if frame%24==0:
            print('BAKED',frame,flush=True)
    rig.animation_data.action.name='R21 | Mount and take shield and lance'
    for obj in all_props:
        obj.animation_data.action.name='R21 | Mount | '+obj.name
    body.data.shape_keys.animation_data.action.name='R21 | Mount | dependent skirt drape'
    linear_keys()
    scene.render.fps=24
    scene.frame_start=1
    scene.frame_end=N
    scene['r21_motion']=json.dumps(dict(action='mount',look=LOOK,frames=[1,N],fps=24,
        source_sha256=SOURCE_SHA,cloth='initial fitted binding, NOT native cloth bake'))
    scene.frame_set(1)
    for obj in scene.objects:
        obj.hide_set(False)
        obj.hide_viewport=False
    bpy.context.preferences.filepaths.save_version=0
    mount=out/'crusader_mount_r21.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(mount),compress=True)
    # Reverse the complete supported transfer, including return of both items.
    for obj in [rig]+all_props+[body.data.shape_keys]:
        action=obj.animation_data.action
        action.name=action.name.replace('Mount','Dismount')
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for key in fc.keyframe_points:
                            key.co.x=N+1-key.co.x
                        fc.update()
    scene['r21_motion']=json.dumps(dict(action='dismount',look=LOOK,frames=[1,N],fps=24,
        source_sha256=SOURCE_SHA,cloth='initial fitted binding, NOT native cloth bake'))
    scene.frame_set(1)
    dismount=out/'crusader_dismount_r21.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(dismount),compress=True)
    receipt['candidates']={p.name:sha(p) for p in (mount,dismount)}
    receipt['samples']=samples
    (out/'build.json').write_text(json.dumps(receipt,indent=2))
    print('SAVED',receipt['candidates'],flush=True)


if __name__=='__main__':
    main(*map(Path,sys.argv[sys.argv.index('--')+1:][:2]))
