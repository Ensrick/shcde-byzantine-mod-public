"""Bounded rear-edge edit, preservation hashes and evaluated static measurements."""
import bpy, json, hashlib, math, numpy as np
from pathlib import Path

HERE=Path(__file__).resolve().parent
R=HERE.parents[3]
OUT=R/'art/cataphract/review/rear_trim_r7'
FRONT='Cataphract_R6_Front_Quarter_Armor'
OLD_HIND='Cataphract_R6_Hind_Quarter_Armor'
HIND='Cataphract_R7_Hind_Quarter_Armor'
GROUP='R6_Anatomical_Hind'
BLOCKERS=['Kenchoo_Body_CC0_Gaits_PROOF', FRONT,
 'Cataphract_R6_Original_Straps_Stirrups','Cataphract_R6_Team_Saddle_Blanket',
 'Cataphract_R6_Curved_Saddle_Seat','Cataphract_Varangian_Torso_R1',
 'Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Varangian_Gloved_Hands_R2',
 'Cataphract_Native_Cloth_Cloak_R1']

sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
digest=lambda x:hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()

def matrix(m):return list(map(list,m))

def mesh_hash(ob,exclude_group=None):
 excluded=ob.vertex_groups[exclude_group].index if exclude_group else -1
 return digest({'co':[list(v.co) for v in ob.data.vertices],
  'edges':[list(e.vertices) for e in ob.data.edges],
  'faces':[list(p.vertices) for p in ob.data.polygons],
  'uv':{l.name:[list(x.uv) for x in l.data] for l in ob.data.uv_layers},
  'groups':[g.name for g in ob.vertex_groups],
  'weights':[[[g.group,g.weight] for g in v.groups if g.group!=excluded] for v in ob.data.vertices],
  'material_indices':[p.material_index for p in ob.data.polygons],
  'shape_keys':{k.name:[list(v.co) for v in k.data] for k in ob.data.shape_keys.key_blocks} if ob.data.shape_keys else None})

def state(ob):
 return {'basis':matrix(ob.matrix_basis),'parent_inverse':matrix(ob.matrix_parent_inverse),
  'parent':ob.parent.name if ob.parent else None,'parent_type':ob.parent_type,'parent_bone':ob.parent_bone,
  'hide_render':ob.hide_render,'hide_viewport':ob.hide_viewport,
  'modifiers':[(m.name,m.type,m.show_render,m.show_viewport) for m in ob.modifiers],
  'materials':[(s.link,s.material.name if s.material else None) for s in ob.material_slots] if ob.type=='MESH' else [],
  'action':ob.animation_data.action.name if ob.animation_data and ob.animation_data.action else None}

def rig_hash(ob):
 return digest({'pose':{b.name:matrix(b.matrix_basis) for b in ob.pose.bones},
  'rest':{b.name:matrix(b.matrix_local) for b in ob.data.bones}})

def material_hash(mat):
 def socket_value(s):
  v=getattr(s,'default_value',None)
  if isinstance(v,(str,int,float,bool)) or v is None:return v
  try:return list(v)
  except TypeError:return str(v)
 return digest({'use_nodes':mat.use_nodes,'diffuse':list(mat.diffuse_color),
  'nodes':[{'name':n.name,'type':n.bl_idname,'image':n.image.name if n.type=='TEX_IMAGE' and n.image else None,
   'inputs':[socket_value(s) for s in n.inputs], 'outputs':[socket_value(s) for s in n.outputs]} for n in mat.node_tree.nodes] if mat.node_tree else [],
  'links':[(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in mat.node_tree.links] if mat.node_tree else []})

def lower_bounds(ob,gk):
 co,tr=gk.world_mesh(ob);used=np.unique(tr);assert len(used)>1000,(ob.name,len(used))
 low=co[used];low=low[(low[:,2]>.59)&(low[:,2]<.98)];assert len(low)>100
 return {'used_vertices':len(used),'triangles':len(tr),'lower_flank_Y_bounds_m':[float(low[:,1].min()),float(low[:,1].max())]}

def gap(gk,hind):
 a=lower_bounds(bpy.data.objects[FRONT],gk);b=lower_bounds(bpy.data.objects[hind],gk)
 return b['lower_flank_Y_bounds_m'][0]-a['lower_flank_Y_bounds_m'][1],{FRONT:a,hind:b}

def rear_limit(z,offset):
 t=max(0.,min(1.,(z-1.03)/.29));s=t*t*(3-2*t)
 return -.175+.20*s+offset
