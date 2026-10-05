"""Native part labels, trim-only shader changes and independent snapshots."""
import bpy,hashlib,json,sys,numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(H.parent/'design_r15'),str(R/'art/tools')]
import preservation as pv,gear_kit as gk
SWORD='Mameluke_Sabre_Roll_Corrected_R10'
CASE='Mameluke_R38_Matching_Sabre_Scabbard'
RINGS=['Mameluke_R38_Scabbard_Suspension_Ring_1','Mameluke_R38_Scabbard_Suspension_Ring_2']
LIP='Mameluke_R38_Bow_Case_Rolled_Lip'
HILT='Mameluke_Sabre_Hilt_R41'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def value(v):
 if isinstance(v,(str,float,int,bool)) or v is None:return v
 if hasattr(v,'name'):return v.name
 return list(v)
def graph(mat):
 if not mat.use_nodes:return {'nodes':{'NO_NODES':('surface',list(mat.diffuse_color),mat.metallic,mat.roughness,None,None,None)},'links':set()}
 return {'nodes':{n.name:(n.bl_idname,[(i.name,value(i.default_value)) for i in n.inputs if hasattr(i,'default_value')],[(o.name,value(o.default_value)) for o in n.outputs if hasattr(o,'default_value')],getattr(n,'blend_type',None),getattr(n,'operation',None),n.image.name if n.type=='TEX_IMAGE' and n.image else None) for n in mat.node_tree.nodes},'links':{(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in mat.node_tree.links}}
def snap():
 normals={};attrs={}
 for o in bpy.context.scene.objects:
  if o.type!='MESH':continue
  a=np.empty(len(o.data.loops)*3,np.float32);o.data.corner_normals.foreach_get('vector',a)
  normals[o.name]=hashlib.sha256(a.tobytes()).hexdigest()
  attrs[o.name]={}
  for x in o.data.attributes:
   signature=None
   if x.data_type=='FLOAT':
    a=np.empty(len(x.data),np.float32);x.data.foreach_get('value',a);signature=hashlib.sha256(a.tobytes()).hexdigest()
   attrs[o.name][x.name]=(x.domain,x.data_type,signature)
 return {'geo':pv.geometry_snapshot(),'normals':normals,'attrs':attrs,'pose':pv.poses(),
 'rest':{o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'},
 'objects':{o.name:(list(map(list,o.matrix_world)),o.hide_render,o.hide_viewport,o.hide_get(),o.parent.name if o.parent else None,o.parent_type,o.parent_bone) for o in bpy.context.scene.objects},
 'bindings':{o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type in ('MESH','CURVE')},
 'mats':{m.name:graph(m) for m in bpy.data.materials},
 'images':{im.name:hashlib.sha256(im.packed_file.data).hexdigest() for im in bpy.data.images if im.packed_file},
 'curves':{o.name:(o.data.dimensions,o.data.bevel_depth,o.data.bevel_resolution,[(s.type,[list(p.co) for p in s.points]) for s in o.data.splines]) for o in bpy.context.scene.objects if o.type=='CURVE'}}
def hilt_faces(me):
 adj=[set() for v in me.vertices]
 for e in me.edges:
  a,b=e.vertices;adj[a].add(b);adj[b].add(a)
 seen=set();selected=set()
 for i in range(len(adj)):
  if i in seen:continue
  stack=[i];seen.add(i);vs=[]
  while stack:
   v=stack.pop();vs.append(v)
   for j in adj[v]:
    if j not in seen:seen.add(j);stack.append(j)
  if max(me.vertices[v].co.x for v in vs)<.04:selected.update(vs)
 return [int(all(v in selected for v in p.vertices)) for p in me.polygons]
def recolor(ob,trim,palette,role,hilt=False):
 old=ob.material_slots[0].material;old.use_fake_user=True
 mat=old.copy();mat.name=f'Mameluke_R41_{trim}_{role}'
 ob.material_slots[0].link='OBJECT';ob.material_slots[0].material=mat
 nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 source=bs.inputs['Base Color'].links[0].from_socket if bs.inputs['Base Color'].is_linked else None
 def node(kind,name):
  n=nt.nodes.new(kind);n.name=name+' R41';n.label=n.name;return n
 if source is None:
  rgb=node('ShaderNodeRGB','Original constant color');rgb.outputs[0].default_value=bs.inputs['Base Color'].default_value;source=rgb.outputs[0]
 bw=node('ShaderNodeRGBToBW','Native surface wear');nt.links.new(source,bw.inputs[0])
 remap=node('ShaderNodeMapRange','Native wear luminance');remap.clamp=True
 for name,v in [('From Min',0),('From Max',.55),('To Min',0),('To Max',1)]:remap.inputs[name].default_value=v
 nt.links.new(bw.outputs[0],remap.inputs['Value'])
 color=node('ShaderNodeMixRGB','Exact armor trim palette');color.inputs[1].default_value=palette[0];color.inputs[2].default_value=palette[1]
 nt.links.new(remap.outputs[0],color.inputs[0])
 if hilt:
  # A hidden earlier sabre shares this mesh. Isolate only the visible sabre's
  # datablock before adding the semantic attribute; keep coordinates exact.
  ob.data=ob.data.copy()
  a=ob.data.attributes.new(HILT,'FLOAT','FACE');faces=hilt_faces(ob.data)
  for x,v in zip(a.data,faces):x.value=v
  attr=node('ShaderNodeAttribute','Native disconnected hilt region');attr.attribute_name=HILT
  metal=node('ShaderNodeMath','Original metal only');metal.operation='GREATER_THAN';metal.inputs[1].default_value=.45
  nt.links.new(bs.inputs['Metallic'].links[0].from_socket,metal.inputs[0])
  mask=node('ShaderNodeMath','Hilt metal intersection');mask.operation='MULTIPLY';nt.links.new(attr.outputs['Fac'],mask.inputs[0]);nt.links.new(metal.outputs[0],mask.inputs[1])
  mix=node('ShaderNodeMixRGB','Trim only on hilt metal');nt.links.new(mask.outputs[0],mix.inputs[0]);nt.links.new(source,mix.inputs[1]);nt.links.new(color.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
 else:nt.links.new(color.outputs[0],bs.inputs['Base Color'])
 return {'object':ob.name,'original_material':old.name,'candidate_material':mat.name,'role':role,'hilt_only':hilt,'palette':palette}
