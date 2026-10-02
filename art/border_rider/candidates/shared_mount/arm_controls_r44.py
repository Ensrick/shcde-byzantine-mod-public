"""Native bounded FK arm controls, with a real hinge and distal forearm twist.

Candidate-only: add controls to a copy of the assembled rig. Never edit the
original .blend. Bone coordinates, skin coordinates/UVs and digit rest poses
are retained. Only lower-arm weights are split onto a distal twist helper.
"""
import math
import bpy
from mathutils import Matrix,Vector

PREFIX='ANAT_R44_'

def frame(x,y):
    y=y.normalized();x=(x-y*x.dot(y)).normalized()
    return Matrix((x,y,x.cross(y))).transposed()

def rotation_limit(pb,lo,hi):
    c=pb.constraints.new('LIMIT_ROTATION');c.name='Anatomical bounds R44'
    c.owner_space='LOCAL';c.euler_order='XYZ';c.use_transform_limit=True
    for axis,a,b in zip('xyz',lo,hi):
        setattr(c,'use_limit_'+axis,True)
        setattr(c,'min_'+axis,math.radians(a));setattr(c,'max_'+axis,math.radians(b))
    return c

def fixed_location_scale(pb):
    pb.lock_location=(True,True,True);pb.lock_scale=(True,True,True)
    c=pb.constraints.new('LIMIT_LOCATION');c.name='No joint translation R44';c.owner_space='LOCAL'
    for a in 'xyz':
        setattr(c,'use_min_'+a,True);setattr(c,'use_max_'+a,True)
        setattr(c,'min_'+a,0);setattr(c,'max_'+a,0)
    c=pb.constraints.new('LIMIT_SCALE');c.name='No limb stretch R44';c.owner_space='LOCAL'
    for a in 'xyz':
        setattr(c,'use_min_'+a,True);setattr(c,'use_max_'+a,True)
        setattr(c,'min_'+a,1);setattr(c,'max_'+a,1)

def install(rig,side='r'):
    up,lo,ha=('upperarm_'+side,'lowerarm_'+side,'hand_'+side)
    bones=rig.data.bones
    s,e,w=(bones[n].head_local.copy() for n in (up,lo,ha))
    u=(e-s).normalized();f=(w-e).normalized();h=u.cross(f)
    if h.length<.02:raise RuntimeError('Cannot calibrate straight/degenerate elbow')
    h.normalize();flex=math.degrees(u.angle(f))
    kn=(bones['middle_01_'+side].head_local-w).normalized()
    radial=bones['index_01_'+side].head_local-bones['pinky_01_'+side].head_local
    if radial.length<.02:raise RuntimeError('Cannot calibrate wrist knuckle frame')
    names={k:PREFIX+side.upper()+'_'+k for k in ('Shoulder','Elbow_Hinge','Forearm_Twist','Wrist')}
    if any(n in bones for n in names.values()):raise RuntimeError('Controls already installed')
    rest={n:bones[n].matrix_local.copy() for n in (up,lo,ha)}
    bpy.context.view_layer.objects.active=rig;rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT');eb=rig.data.edit_bones
    def add(key,pos,r,length,parent):
        b=eb.new(names[key]);b.head=pos;b.tail=pos+r.col[1]*length
        b.align_roll(r.col[2]);b.parent=eb[parent];b.use_connect=False;b.use_deform=key=='Forearm_Twist'
        return b
    add('Shoulder',s,frame(h,u),.12,eb[up].parent.name)
    eb[up].use_connect=False;eb[up].parent=eb[names['Shoulder']]
    add('Elbow_Hinge',e,frame(h,f),.12,up)
    eb[lo].use_connect=False;eb[lo].parent=eb[names['Elbow_Hinge']]
    add('Forearm_Twist',e,frame(h,f),(w-e).length,lo)
    add('Wrist',w,frame(radial,kn),.10,names['Forearm_Twist'])
    eb[ha].use_connect=False;eb[ha].parent=eb[names['Wrist']]
    # Connected-bone reparenting must never snap an original joint to a
    # control's display tail. Restore original armature-space rest matrices.
    for n,m in rest.items():eb[n].matrix=m
    bpy.ops.object.mode_set(mode='POSE')
    for key in ('Shoulder','Elbow_Hinge','Forearm_Twist'):
        if rig.data.bones[names[key]].matrix_local.to_3x3().col[0].dot(h)<.99999:
            raise RuntimeError('Control hinge axis was not installed: '+key)
    # The original deformation bones are adapters, not freely poseable controls.
    # Their original rest matrices remain intact; the new calibrated parents move them.
    for n in (up,lo,ha):
        pb=rig.pose.bones[n];pb.matrix_basis=Matrix.Identity(4)
        pb.rotation_mode='XYZ';pb.lock_rotation=(True,True,True)
        rotation_limit(pb,(0,0,0),(0,0,0));fixed_location_scale(pb)
        pb['author_via']=names['Shoulder' if n==up else 'Elbow_Hinge' if n==lo else 'Wrist']
    limits={
        'Shoulder':((-60,-60,-45),(80,60,45)),
        'Elbow_Hinge':((5-flex,0,0),(130-flex,0,0)),
        'Forearm_Twist':((0,-70,0),(0,70,0)),
        'Wrist':((-35,0,-15),(35,0,15)),
    }
    for key,n in names.items():
        pb=rig.pose.bones[n];pb.rotation_mode='XYZ';pb.matrix_basis=Matrix.Identity(4)
        rotation_limit(pb,*limits[key]);fixed_location_scale(pb)
        pb.lock_rotation=tuple(limits[key][0][i]==limits[key][1][i] for i in range(3))
        pb['role']=key;pb['bounds_deg']=[list(x) for x in limits[key]]
    # Split forearm twist progressively: the hinge skin remains on lowerarm;
    # only the distal sleeve/arm rolls. Hand follows the twist via the hierarchy.
    meshes=[]
    for obj in bpy.data.objects:
        if obj.type!='MESH' or not any(m.type=='ARMATURE' and m.object==rig for m in obj.modifiers):continue
        group=obj.vertex_groups.get(lo)
        if group is None:continue
        selected=[(v.index,next((g.weight for g in v.groups if g.group==group.index),0)) for v in obj.data.vertices]
        selected=[(i,v) for i,v in selected if v>1e-7]
        if not selected:continue
        target=obj.vertex_groups.new(name=names['Forearm_Twist'])
        to_rig=rig.matrix_world.inverted()@obj.matrix_world
        for i,weight in selected:
            t=((to_rig@obj.data.vertices[i].co-e).dot(f))/(w-e).length
            t=min(1,max(0,(t-.25)/.55));t=t*t*(3-2*t)
            group.add([i],weight*(1-t),'REPLACE')
            if t>0:target.add([i],weight*t,'REPLACE')
        meshes.append({'mesh':obj.name,'selected_vertices':len(selected)})
    if not meshes:raise RuntimeError('No forearm skin selected')
    for n,m in rest.items():
        if max(abs(m[i][j]-rig.data.bones[n].matrix_local[i][j]) for i in range(4) for j in range(4))>2e-6:
            raise RuntimeError('Original rest matrix changed: '+n)
    bpy.ops.object.mode_set(mode='OBJECT');bpy.context.view_layer.update()
    rig['anatomical_controls_r44']=side
    return {'side':side,'controls':names,'limits_deg':{k:[list(x) for x in v] for k,v in limits.items()},
            'source_flex_deg':flex,'hinge_world_rest':list(h),'skin_regions':meshes}

def validate_structure(rig,setup):
    if rig.get('anatomical_controls_r44')!=setup['side']:raise ValueError('Unprotected arm rig')
    def active(pb,label,kind):
        c=pb.constraints.get(label)
        if c is None or c.type!=kind or c.mute or c.influence!=1 or c.owner_space!='LOCAL':
            raise ValueError('Disabled or changed joint guard '+pb.name+' / '+label)
        return c
    def frozen_transforms(pb):
        for label,kind,value in (('No joint translation R44','LIMIT_LOCATION',0),
                                 ('No limb stretch R44','LIMIT_SCALE',1)):
            c=active(pb,label,kind)
            for a in 'xyz':
                if not getattr(c,'use_min_'+a) or not getattr(c,'use_max_'+a) or abs(getattr(c,'min_'+a)-value)>1e-6 or abs(getattr(c,'max_'+a)-value)>1e-6:
                    raise ValueError('Changed translation/scale guard '+pb.name)
    for key,n in setup['controls'].items():
        pb=rig.pose.bones.get(n)
        if pb is None:raise ValueError('Missing anatomical control '+n)
        c=active(pb,'Anatomical bounds R44','LIMIT_ROTATION')
        if c.euler_order!='XYZ':raise ValueError('Changed anatomical rotation order '+n)
        lo,hi=setup['limits_deg'][key]
        for a,x,y in zip('xyz',lo,hi):
            if not getattr(c,'use_limit_'+a) or abs(getattr(c,'min_'+a)-math.radians(x))>1e-6 or abs(getattr(c,'max_'+a)-math.radians(y))>1e-6:
                raise ValueError('Changed joint bounds '+n)
        frozen_transforms(pb)
    for n in ('upperarm_'+setup['side'],'lowerarm_'+setup['side'],'hand_'+setup['side']):
        pb=rig.pose.bones[n];c=active(pb,'Anatomical bounds R44','LIMIT_ROTATION')
        if c.euler_order!='XYZ':raise ValueError('Changed deformation rotation order '+n)
        for a in 'xyz':
            if not getattr(c,'use_limit_'+a) or abs(getattr(c,'min_'+a))>1e-6 or abs(getattr(c,'max_'+a))>1e-6:
                raise ValueError('Widened deformation-bone guard '+n)
        frozen_transforms(pb)

def set_pose(rig,setup,shoulder=(0,0,0),elbow_flex=None,forearm_roll=0,wrist=(0,0)):
    # Fail before accepting a request. Native constraints additionally protect
    # the evaluated rig when UI/raw-channel input bypasses this API.
    validate_structure(rig,setup)
    if len(shoulder)!=3 or len(wrist)!=2:raise ValueError('Wrong number of anatomical controls')
    if elbow_flex is None:elbow_flex=setup['source_flex_deg']
    values={'Shoulder':shoulder,'Elbow_Hinge':(elbow_flex-setup['source_flex_deg'],0,0),
            'Forearm_Twist':(0,forearm_roll,0),'Wrist':(wrist[0],0,wrist[1])}
    for key,angles in values.items():
        lo,hi=setup['limits_deg'][key]
        if any(not math.isfinite(v) or not a<=v<=b for v,a,b in zip(angles,lo,hi)):
            raise ValueError('Rejected '+key+' angles '+str(angles))
    for key,angles in values.items():
        rig.pose.bones[setup['controls'][key]].rotation_euler=tuple(math.radians(x) for x in angles)
    bpy.context.view_layer.update()
