"""Read-only continuation of the shared climb on the approved Hoplite model."""
import sys,json,math,hashlib
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;HOPLITE=HERE.parents[2];ART=HOPLITE.parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(HOPLITE/'actions'),str(HOPLITE/'gear'),str(HOPLITE/'sprites')]
import b1_common as b1,b2_common as b2,b3_common,beard_variant
import render_sprites as rs
ACTION='Hoplite_Ladder_Climb_Phases'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def poses():return rs.load_block({'blocks':{'clip':{'source':'ladder_candidate/round2/climb.json','action':ACTION}}},'clip')[0]
def stow(ctx,back=.37):
 shield=ctx.props[b2.SHIELD]
 first=poses()[1];b1.apply_pose(ctx,first)
 # Original review mount in the current rig's own frame; painted face points back.
 socket=ctx.rig.matrix_world @ Matrix.Translation((0,back,1.52))
 wanted=socket @ b2.L(b2.STRAP_PROP).inverted()
 pb=ctx.rig.pose.bones['spine_03'];tail=ctx.rig.matrix_world @ pb.matrix @ Matrix.Translation((0,pb.bone.length,0))
 shield.parent=ctx.rig;shield.parent_type='BONE';shield.parent_bone='spine_03';shield.matrix_parent_inverse=Matrix.Identity(4);shield.matrix_basis=tail.inverted() @ wanted
 ctx.props[b2.SPEAR].hide_render=False;bpy.context.view_layer.update()

def guide(ctx):
 verts=[];faces=[]
 def box(x0,x1,y0,y1,z0,z1):
  start=len(verts);verts.extend([(x,y,z) for z in (z0,z1) for y in (y0,y1) for x in (x0,x1)])
  faces.extend([tuple(start+i for i in f) for f in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]])
 for x in (-.24,.24):box(x-.022,x+.022,-.228,-.172,-1.5,4.5)
 for n in range(-5,15):
  z=.25+.3*n;box(-.24,.24,-.217,-.183,z-.017,z+.017)
 mesh=bpy.data.meshes.new('Hoplite_Review_Ladder_Mesh');mesh.from_pydata(verts,[],faces);mesh.update()
 obj=bpy.data.objects.new('Hoplite_Review_Ladder',mesh);ctx.scene.collection.objects.link(obj);obj.parent=ctx.rig;obj.matrix_basis=Matrix.Identity(4)
 mat=bpy.data.materials.new('Hoplite_Review_Ladder_Wood');mat.use_nodes=True;bsdf=mat.node_tree.nodes['Principled BSDF'];bsdf.inputs['Base Color'].default_value=(.22,.115,.045,1);bsdf.inputs['Roughness'].default_value=.8;mesh.materials.append(mat)
 return obj

def selection(ctx):
 chains=[f'{name}_{side}' for side in 'lr' for name in ('upperarm','lowerarm','hand','thigh','calf','foot')]
 assert all(n in ctx.rig.pose.bones for n in chains)
 selected={n:0 for n in chains}
 for obj in ctx.skinned:
  names={g.index:g.name for g in obj.vertex_groups}
  for v in obj.data.vertices:
   for g in v.groups:
    if names[g.group] in selected and g.weight>0:selected[names[g.group]]+=1
 assert all(selected.values()),selected
 return selected
