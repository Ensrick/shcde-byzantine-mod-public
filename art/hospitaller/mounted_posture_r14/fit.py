"""Native fixed-length limbs, local static garment fit, and supported shield."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_ray_tri


def update():
    bpy.context.view_layer.update()


def evaluated(obj):
    e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
    p=[e.matrix_world@v.co for v in m.vertices];f=[tuple(t.vertices) for t in m.loop_triangles]
    e.to_mesh_clear()
    return p,f


def world(rig,bone):
    return rig.matrix_world@bone.matrix


def position(rig,bone,end=False):
    return rig.matrix_world@(bone.tail if end else bone.head)


def set_rotation(rig,bone,q):
    assert bone.rotation_mode=='QUATERNION'
    parent=world(rig,bone.parent).to_quaternion() if bone.parent else rig.matrix_world.to_quaternion()
    rest=(bone.parent.bone.matrix_local.inverted()@bone.bone.matrix_local).to_quaternion() if bone.parent else bone.bone.matrix_local.to_quaternion()
    bone.rotation_quaternion=(parent@rest).inverted()@q
    update()


def elbow_circle(a,c,l1,l2,guide):
    delta=c-a;distance=delta.length
    assert abs(l1-l2)+1e-5<distance<l1+l2-1e-5
    axis=delta.normalized();along=(l1*l1-l2*l2+distance*distance)/(2*distance)
    center=a+axis*along;radius=math.sqrt(l1*l1-along*along)
    pole=guide-center;pole-=axis*pole.dot(axis)
    assert pole.length>1e-5
    return center+pole.normalized()*radius


def limb(rig,side,kind,target,guide,straight_hand=True,foot_q=None):
    names=('Arm','ForeArm','Hand') if kind=='arm' else ('UpLeg','Leg','Foot')
    upper,lower,distal=[rig.pose.bones['mixamorig:'+side+n] for n in names]
    a=position(rig,upper);u=position(rig,upper,True)-a
    v=position(rig,lower,True)-position(rig,lower)
    hinge=u.normalized().cross(v.normalized()).normalized()
    calibration=Matrix((hinge,u.normalized(),hinge.cross(u.normalized())))@world(rig,upper).to_3x3()
    elbow=elbow_circle(a,Vector(target),u.length,v.length,Vector(guide))
    up=(elbow-a).normalized();lo=(Vector(target)-elbow).normalized();normal=up.cross(lo).normalized()
    lower_q=world(rig,lower).to_quaternion()
    hand_q=world(rig,distal).to_quaternion()
    hand_axis=(position(rig,distal,True)-position(rig,distal)).normalized()
    set_rotation(rig,upper,(Matrix((normal,up,normal.cross(up))).transposed()@calibration).to_quaternion())
    set_rotation(rig,lower,v.normalized().rotation_difference(lo)@lower_q)
    set_rotation(rig,distal,foot_q if foot_q is not None else hand_axis.rotation_difference(lo)@hand_q if straight_hand else hand_q)
    error=(position(rig,distal)-Vector(target)).length
    connection=max((position(rig,upper,True)-position(rig,lower)).length,
                   (position(rig,lower,True)-position(rig,distal)).length)
    assert error<2e-5 and connection<2e-5,(error,connection)
    return dict(target=list(target),elbow_or_knee=list(position(rig,lower)),endpoint_error_m=error,
                connection_error_m=connection,segment_lengths_m=[u.length,v.length],
                distal_axis_angle_degrees=math.degrees(lo.angle((position(rig,distal,True)-position(rig,distal)).normalized())))


def skin_matrix(obj,rig,vertex):
    transforms=[]
    for g in vertex.groups:
        bone=rig.pose.bones.get(obj.vertex_groups[g.group].name)
        if bone and g.weight>0:
            transforms.append((g.weight,bone.matrix@bone.bone.matrix_local.inverted()))
    total=sum(w for w,m in transforms)
    assert total>0
    matrix=Matrix(np.sum([np.array(m)*(w/total) for w,m in transforms],axis=0).tolist())
    return rig.matrix_world@matrix@rig.matrix_world.inverted()@obj.matrix_world


def capsule_fit(points,a,b,radius,clearance=.008):
    moved=0
    axis=b-a
    for i,p in enumerate(points):
        t=max(0,min(1,(p-a).dot(axis)/axis.length_squared))
        nearest=a+axis*t
        delta=p-nearest
        if delta.length<radius+clearance:
            assert delta.length>1e-6
            points[i]=nearest+delta.normalized()*(radius+clearance)
            moved+=1
    return moved


def soft_envelope(points,a,b,reach,push):
    """Monotone radial displacement preserves separation of cloth shell layers."""
    assert push*1.5/reach<1
    axis=b-a
    for i,p in enumerate(points):
        t=max(0,min(1,(p-a).dot(axis)/axis.length_squared))
        nearest=a+axis*t;delta=p-nearest;r=delta.length
        if 1e-6<r<reach:
            u=r/reach
            points[i]=p+delta.normalized()*push*(1-u*u*(3-2*u))


def tree(points,faces):
    assert points and faces, 'Empty contact selector is not evidence'
    return BVHTree.FromPolygons(points,faces,all_triangles=True)


def crossings(a,af,b,bf):
    """BVH candidates followed by segment/triangle intersection, not box counts."""
    result=[]
    for i,j in tree(a,af).overlap(tree(b,bf)):
        av=[a[k] for k in af[i]];bv=[b[k] for k in bf[j]]
        found=False
        for edge,triangle in ((av,bv),(bv,av)):
            for p,q in zip(edge,edge[1:]+edge[:1]):
                delta=q-p
                if delta.length<1e-8:
                    continue
                hit=intersect_ray_tri(*triangle,delta.normalized(),p,True)
                if hit is not None and 1e-6<(hit-p).dot(delta.normalized())<delta.length-1e-6:
                    found=True;break
            if found:
                break
        if found:
            result.append((i,j))
    return result


def clear_surface(points,faces,obstacle,obstacle_faces,direction,step=.004,iterations=80):
    """Localized static fit with real triangle crossings and a feathered boundary."""
    adjacent=[set() for p in points]
    for face in faces:
        for i in face:
            adjacent[i].update(set(face)-{i})
    first=len(crossings(points,faces,obstacle,obstacle_faces))
    history=[first]
    for iteration in range(iterations):
        pairs=crossings(points,faces,obstacle,obstacle_faces)
        if not pairs:
            break
        affected={i:1.0 for a,b in pairs for i in faces[a]}
        for falloff in (.65,.35,.15):
            for i in list(affected):
                for j in adjacent[i]:
                    if j not in affected:
                        affected[j]=falloff
        for i,w in affected.items():
            points[i]+=direction*step*w
        history.append(len(pairs))
    final=len(crossings(points,faces,obstacle,obstacle_faces))
    return dict(before=first,after=final,iterations=len(history)-1,step_m=step,direction=list(direction))


def body_regions(obj):
    # Components distinguish actual trousers/boots from cloth weighted to leg bones.
    import gear
    points,faces=evaluated(obj)
    named={g.name.removeprefix('R14 REGION '):g.index for g in obj.vertex_groups if g.name.startswith('R14 REGION ')}
    if named:
        ids={n:{v.index for v in obj.data.vertices if any(g.group==index and g.weight>.99 for g in v.groups)}
             for n,index in named.items()}
        return points,{n:[t for t in faces if set(t)<=selected] for n,selected in ids.items()},ids
    parts=gear.components(obj.data,weld=True)
    legs=set(i for ids in parts if len(ids)==160 for i in ids)
    mail=set(next(ids for ids in parts if len(ids)==95))
    main=set(next(ids for ids in parts if len(ids)==930))
    result={'legs':legs,'mail_skirt':mail,'outer_skirt':{i for i in main if points[i].z<1.50}}
    for side in ('Right','Left'):
        for role,terms in (('arm',[side+'Arm',side+'ForeArm']),('hand',[side+'Hand'])):
            groups={g.index for g in obj.vertex_groups if any(t in g.name for t in terms)}
            result[side+'_'+role]={v.index for v in obj.data.vertices
                if any(g.group in groups and g.weight>.1 for g in v.groups)}
    return points,{name:[t for t in faces if set(t)<=ids] for name,ids in result.items()},result


def seated_skirt(points,ids,layer,rest,hip):
    """Fit existing front/back skirt panels around the seated leg envelope."""
    rows=[(1.00,.54,.39,-.10),(1.16,.54,.39,-.10),(1.32,.47,.37,-.10),
          (1.50,.23,.20,-.04),(1.54,.20,.16,-.04)]
    for i in ids:
        p=points[i];bind=rest[i]
        z=1.53-(hip.z-bind.z)*.75
        low,high=(rows[0],rows[0]) if z<rows[0][0] else (rows[-1],rows[-1])
        for a,b in zip(rows,rows[1:]):
            if a[0]<=z<=b[0]:
                low,high=a,b;break
        t=0 if low==high else (z-low[0])/(high[0]-low[0])
        rx,ry,cy=[low[j]+(high[j]-low[j])*t for j in range(1,4)]
        rx+=layer;ry+=layer
        radial=Vector((bind.x/.28,(bind.y-hip.y)/.20,0));r=radial.length
        assert r>1e-5
        points[i]=Vector((radial.x/r*rx,cy+radial.y/r*ry,z))


def freeze_copy(old,name):
    points,faces=evaluated(old)
    new=old.copy()
    new.data=bpy.data.meshes.new_from_object(old.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    new.name=name
    bpy.context.scene.collection.objects.link(new)
    new.animation_data_clear()
    for modifier in list(new.modifiers):
        new.modifiers.remove(modifier)
    new.hide_render=False
    old.hide_render=True
    update()
    return new,points


def parent_keep(obj,rig,bone):
    update();matrix=obj.matrix_world.copy()
    obj.parent=rig;obj.parent_type='BONE';obj.parent_bone=bone
    update();obj.matrix_world=matrix
    update()
    # Reassign after the dependency graph has evaluated the new parent.
    obj.matrix_world=matrix
    update()


def mesh_object(name,points,faces,materials):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata([tuple(p) for p in points],[],faces);mesh.update()
    for material in materials:
        mesh.materials.append(material)
    obj=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(obj)
    return obj


def tube(name,centers,x,y,radii,material,segments=24):
    pts=[]
    for center,radius in zip(centers,radii):
        pts.extend(center+radius*(x*math.cos(n*math.tau/segments)+y*math.sin(n*math.tau/segments)) for n in range(segments))
    faces=[]
    for row in range(len(centers)-1):
        for n in range(segments):
            a=row*segments+n;b=row*segments+(n+1)%segments
            faces.append((a,b,b+segments,a+segments))
    return mesh_object(name,pts,faces,[material])
