"""Static-preserving R43 arm-gear binding correction for pose experiments.

The body has a world-height map after skinning; later imported arm gear had its
height offset baked into the bind mesh. Move that offset after skinning too.
Original donor coordinates, UVs, materials, finger poses and weights stay intact.
"""
import json
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
import gear_kit as gk

META=json.loads((Path(__file__).parents[1]/'model_edits/r5/manifest.json').read_text())
FLOOR=META['floor_z_m'];NECK=META['neck_anchor_z_m'];DELTA=META['height_delta_m']
FACTOR=1+DELTA/(NECK-FLOOR)

def inverse_height(point):
 p=Vector(point)
 if p.z>NECK+DELTA:p.z-=DELTA
 elif p.z>FLOOR:p.z=(p.z+FLOOR*(FACTOR-1))/FACTOR
 return p

def forward_height(point):
 p=Vector(point);p.z+=DELTA*float(np.clip((p.z-FLOOR)/(NECK-FLOOR),0,1));return p

def height_direction(point,direction,inverse=False):
 p=Vector(point);d=Vector(direction)
 if FLOOR<p.z<(NECK+DELTA if inverse else NECK):d.z*=1/FACTOR if inverse else FACTOR
 return d.normalized()

def add_height(obj):
 ng=bpy.data.node_groups.new('Lord guard | dynamic gear stature '+obj.name,'GeometryNodeTree')
 ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
 ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
 ns=ng.nodes;lk=ng.links
 inp=ns.new('NodeGroupInput');out=ns.new('NodeGroupOutput');sp=ns.new('GeometryNodeSetPosition')
 lk.new(inp.outputs['Geometry'],sp.inputs['Geometry']);lk.new(sp.outputs['Geometry'],out.inputs['Geometry'])
 pos=ns.new('GeometryNodeInputPosition');dot=ns.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT'
 dot.inputs[1].default_value=tuple(obj.matrix_world[2][:3]);lk.new(pos.outputs['Position'],dot.inputs[0])
 add=ns.new('ShaderNodeMath');add.operation='ADD';add.inputs[1].default_value=obj.matrix_world[2][3];lk.new(dot.outputs['Value'],add.inputs[0])
 ramp=ns.new('ShaderNodeMapRange');ramp.clamp=True
 for n,v in [('From Min',FLOOR),('From Max',NECK),('To Min',0),('To Max',DELTA)]:ramp.inputs[n].default_value=v
 lk.new(add.outputs[0],ramp.inputs['Value'])
 offset=ns.new('ShaderNodeVectorMath');offset.operation='SCALE';offset.inputs[0].default_value=obj.matrix_world.inverted().to_3x3()@Vector((0,0,1))
 lk.new(ramp.outputs['Result'],offset.inputs['Scale']);lk.new(offset.outputs['Vector'],sp.inputs['Offset'])
 obj.modifiers.new('Lord guard | stature after arm skinning','NODES').node_group=ng

def correct_bindings(rig,names=None):
 report={}
 for name in (names or ['Lord_Nordwar_Glove_R','Lord_Nordwar_Glove_L','Lord_Varangian_Bracer_R','Lord_Varangian_Bracer_L']):
  obj=bpy.data.objects[name];visible_source,_=gk.world_mesh(obj)
  # These sleeves have topology-changing subdivision/thickness. Bind a derived
  # copy of their actual evaluated surface and interpolated weights; keep the
  # original object/stack untouched and hidden in the candidate.
  derived=False
  if name.startswith('Lord_Gilded_Shoulder_'):
   original=obj;deps=bpy.context.evaluated_depsgraph_get()
   mesh=bpy.data.meshes.new_from_object(original.evaluated_get(deps),preserve_all_data_layers=True,depsgraph=deps)
   obj=bpy.data.objects.new('Lord_Guard_R3_Bound_Sleeve_'+name[-1],mesh);bpy.context.scene.collection.objects.link(obj)
   obj.matrix_world=original.matrix_world.copy()
   for g in original.vertex_groups:obj.vertex_groups.new(name=g.name)
   obj.modifiers.new('Armature','ARMATURE').object=rig
   original.hide_viewport=original.hide_render=True
   obj['guard_source_object']=original.name
   derived=True
  # The original covered hand faces must remain hidden. Temporarily expose them
  # only to obtain a one-to-one full-vertex binding; restore deletion afterwards.
  masks=[]
  for m in obj.modifiers:
   if m.type=='NODES' and any(n.bl_idname=='GeometryNodeDeleteGeometry' for n in m.node_group.nodes):
    masks.append((m,m.show_viewport,m.show_render));m.show_viewport=m.show_render=False
  bpy.context.view_layer.update()
  if derived:co=visible_source.copy()  # before its new Armature would skin twice
  else:co,_=gk.world_mesh(obj)
  assert len(co)==len(obj.data.vertices),(name,len(co),len(obj.data.vertices))
  arm=next(m for m in obj.modifiers if m.type=='ARMATURE')
  assert not arm.use_deform_preserve_volume,'DQS requires its own inverse, not this LBS correction'
  # Retire the static world-position cuff corrections in this candidate only.
  # Their evaluated A-pose result is retained by the replacement bind positions.
  retired=[]
  for old in obj.modifiers:
   if old.type=='NODES' and old not in [m for m,_,_ in masks]:
    retired.append((old.name,old.show_viewport,old.show_render))
    old.show_viewport=old.show_render=False
  names={g.index:g.name for g in obj.vertex_groups}
  transforms={p.name:np.array(rig.matrix_world@p.matrix@p.bone.matrix_local.inverted()@rig.matrix_world.inverted()@obj.matrix_world) for p in rig.pose.bones}
  attr=obj.data.attributes.new('Lord_guard_preheight_bind_position','FLOAT_VECTOR','POINT')
  for v,current in zip(obj.data.vertices,co):
   assert v.groups and abs(sum(g.weight for g in v.groups)-1)<1e-5
   M=sum((transforms[names[g.group]]*g.weight for g in v.groups),np.zeros((4,4)))
   q=np.linalg.solve(M,np.r_[inverse_height(current),1])[:3]
   attr.data[v.index].vector=q
  ng=bpy.data.node_groups.new('Lord guard | preserve donor and correct bind '+name,'GeometryNodeTree')
  ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
  ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
  inp=ng.nodes.new('NodeGroupInput');out=ng.nodes.new('NodeGroupOutput');sp=ng.nodes.new('GeometryNodeSetPosition');a=ng.nodes.new('GeometryNodeInputNamedAttribute');a.data_type='FLOAT_VECTOR';a.inputs['Name'].default_value=attr.name
  ng.links.new(inp.outputs['Geometry'],sp.inputs['Geometry']);ng.links.new(a.outputs['Attribute'],sp.inputs['Position']);ng.links.new(sp.outputs['Geometry'],out.inputs['Geometry'])
  mod=obj.modifiers.new('Lord guard | preheight bind (original donor preserved)','NODES');mod.node_group=ng
  obj.modifiers.move(len(obj.modifiers)-1,0);add_height(obj)
  for m,view,render in masks:m.show_viewport=view;m.show_render=render
  bpy.context.view_layer.update();after,_=gk.world_mesh(obj);err=float(np.max(np.abs(after-visible_source)))
  assert err<2e-6,(name,err)
  report[name]={'vertices':len(co),'A_pose_max_surface_error_m':err,'raw_coordinates_uv_weights_preserved':True,
                'replaced_static_modifiers':retired,
                'bound_display_object':obj.name,'derived_evaluated_copy':derived,
                'operation':'non-destructive preheight bind positions; stature after skinning like actual sleeve'}
 return report
