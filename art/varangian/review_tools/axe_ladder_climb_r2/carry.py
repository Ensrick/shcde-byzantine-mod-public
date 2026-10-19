"""Right-hip rigid carry; blade plane follows body forward/up, no body edits."""
import bpy,math
from mathutils import Matrix,Vector
AXE='Varangian_Core_one_hand_axe_Weapon';LOOP='Varangian climbing axe leather belt loop'
SUSP='Varangian climbing scabbard belt suspension';RIG='Shared_Humanoid_CC0_Rig'

def frame(rig):
    bone=rig.matrix_world@rig.pose.bones['pelvis'].matrix
    rot=bone.to_quaternion().to_matrix()@rig.data.bones['pelvis'].matrix_local.to_quaternion().to_matrix().transposed()
    result=rot.to_4x4();result.translation=bone.translation;return result

def bind(o,world):
    o.animation_data_clear();o.parent=bpy.data.objects[RIG];o.parent_type='BONE';o.parent_bone='pelvis'
    o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update();o.matrix_world=world;bpy.context.view_layer.update()

def configure(dx=0,dy=0,dz=0):
    rig=bpy.data.objects[RIG];axe=bpy.data.objects[AXE];susp=bpy.data.objects[SUSP];loop=bpy.data.objects[LOOP]
    body=frame(rig);old_neck=axe.matrix_world@Vector((0,0,.47));p=body.inverted()@old_neck
    assert p.x>0,'Source should be on character left'
    neck=Vector((-p.x-dx,p.y+dy,p.z+dz))
    mirrored=body@Matrix.Diagonal((-1,1,1,1))@body.inverted()@susp.matrix_world
    bind(susp,mirrored)
    # Blade extends along axe-local+Y; orient it body-forward(-Y), shaft up(+Z).
    world=body@Matrix.Rotation(math.pi,4,'Z');world.translation=body@neck-world.to_3x3()@Vector((0,0,.47))
    bind(axe,world)
    # Rebuild only the new loop's bridge to its relocated actual belt suspension.
    v=[];faces=[]
    for z in (.453,.485):
        for x,y in [(-.029,-.031),(.029,-.031),(.029,.031),(-.029,.031)]:v.append((x,y,z))
    for i in range(4):faces.append((i,(i+1)%4,(i+1)%4+4,i+4))
    sp=[world.inverted()@susp.matrix_world@p.co for p in susp.data.vertices]
    center=sum(sp,Vector())/len(sp);end=Vector((-.029 if center.x<0 else .029,0,.47))
    start=min(sp,key=lambda p:(p-end).length).copy()
    axis=(end-start).normalized();width=axis.cross(Vector((0,0,1)))
    if width.length<.01:width=axis.cross(Vector((0,1,0)))
    width.normalize();width*=.015;thick=axis.cross(width).normalized()*.003;base=len(v)
    for c in (start,end):
        for u,w in [(-1,-1),(1,-1),(1,1),(-1,1)]:v.append(tuple(c+width*u+thick*w))
    for i in range(4):faces.append((base+i,base+(i+1)%4,base+(i+1)%4+4,base+i+4))
    mat=loop.data.materials[0];mesh=bpy.data.meshes.new('Right hip axe loop editable bridge')
    mesh.from_pydata(v,[],faces);mesh.update();mesh.materials.append(mat);loop.data=mesh
    return dict(neck_body_local=list(neck),blade_body_local=[0,-1,0],shaft_body_local=[0,0,1],adjustment_m=[dx,dy,dz],suspension_bridge_start_axe_local=list(start),suspension_bridge_end_axe_local=list(end))
