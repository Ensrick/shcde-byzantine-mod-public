"""Match the triangular shield's rear and diagonal paint to the original kite.

Rigid equipment only. Preserve the approved fit, board, boss, straps and pose.
The actual original kite material/painting is reused, not an edited bitmap.
"""
from pathlib import Path
import hashlib, importlib.util, json
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

H=Path(__file__).resolve().parent

def continuous_stripes(material,pattern):
 """Extend measured interior paint, not the donor silhouette's clipped alpha."""
 row=next(r for r in json.loads((H/'stripe_reference.json').read_text()) if r['key']==pattern)
 assert hashlib.sha256((H.parents[2]/row['source']).read_bytes()).hexdigest()==row['sourceSHA256']
 nt=material.node_tree;n=nt.nodes;l=nt.links
 split=n.new('ShaderNodeSeparateXYZ');split.name='R141_StripeCoordinates'
 l.new(n['R125_PaintOffset'].outputs[0],split.inputs[0])
 def math(label,op,first,second):
  node=n.new('ShaderNodeMath');node.name='R141_'+label;node.operation=op
  for i,value in enumerate((first,second)):
   if isinstance(value,(float,int)):node.inputs[i].default_value=value
   else:l.new(value,node.inputs[i])
  return node.outputs[0]
 image_y=math('ImageY','SUBTRACT',1,split.outputs['Y'])
 slope=math('InteriorSlope','MULTIPLY',split.outputs['X'],row['slopeUV'])
 field=math('UnclippedField','SUBTRACT',image_y,slope)
 field=math('InteriorPhase','SUBTRACT',field,row['phaseUV'])
 field=math('Period','DIVIDE',field,row['periodUV'])
 field=math('Repeat','FRACT',field,0)
 alpha=math('PaintWidth','LESS_THAN',field,row['paintRatio'])
 color=n.new('ShaderNodeRGB');color.name='R141_OriginalPaintColor'
 color.outputs[0].default_value=(*row['paintLinearRGB'],1)
 l.new(alpha,n['R125_PaintedLeather'].inputs[0]);l.new(alpha,n['R125_TeamRegion'].inputs[1])
 l.new(color.outputs[0],n['R125_PaintGrain'].inputs[2])
 return row

def module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def native_uv(carrier,indices):
 """Sample the actual original back/front UV, with a measured nearest surface."""
 data=carrier.data
 uv=next((u for u in data.uv_layers if u.active_render),data.uv_layers.active)
 assert uv,'Original kite has no native texture UV'
 data.calc_loop_triangles()
 triangles=[t for t in data.loop_triangles if data.polygons[t.polygon_index].material_index in indices]
 assert triangles,'Empty semantic kite surface'
 tree=BVHTree.FromPolygons([v.co for v in data.vertices],[tuple(t.vertices) for t in triangles],all_triangles=True)
 def sample(point):
  p,normal,index,distance=tree.find_nearest(point)
  assert p is not None
  tri=triangles[index]
  value=barycentric_transform(p,*[data.vertices[v].co for v in tri.vertices],*[Vector((*uv.data[i].uv,0)) for i in tri.loops])
  return value,distance
 return sample

def correct(gear):
 carrier=gear.carrier;board=gear.objects['board'];transform=gear.objects['anchor'].matrix_basis
 assert carrier.name=='Vanguard_Kite_Shield'
 assert carrier.data.materials[2].name.startswith('Kite_Shield_Back'), 'Wrong rear source'
 rear=[f for f in board.data.polygons if f.material_index==2 and f.normal.y>.5]
 assert rear, 'No broad rear leather faces identified'
 before={m.name for m in board.data.materials}
 data=board.data
 original_uv=next((u.name for u in data.uv_layers if u.active_render),None)
 assert original_uv,'Donor texture UV absent'
 layer=data.uv_layers.new(name='R141_OriginalKiteUV')
 front_sample=native_uv(carrier,{1});back_sample=native_uv(carrier,{2})
 rear_indexes={f.index for f in rear};maximum_distance=0
 for f in data.polygons:
  sample=back_sample if f.index in rear_indexes else front_sample
  for loop_index in f.loop_indices:
   point=transform@data.vertices[data.loops[loop_index].vertex_index].co
   value,distance=sample(point);layer.data[loop_index].uv=value.xy
   maximum_distance=max(maximum_distance,distance)
 data.uv_layers[original_uv].active_render=True
 def material(index,label):
  result=carrier.data.materials[index].copy();result.name='R141_'+label
  nt=result.node_tree;node=nt.nodes.new('ShaderNodeUVMap');node.uv_map=layer.name
  # Explicit vector input on native wear/color maps only. Heraldic painting
  # already has its own named physical projection, and is left separate.
  for tex in nt.nodes:
   if tex.type=='TEX_IMAGE' and not tex.inputs['Vector'].is_linked:
    nt.links.new(node.outputs['UV'],tex.inputs['Vector'])
  return result
 back=material(2,'OriginalKiteRear');data.materials.append(back);back_slot=len(data.materials)-1
 for f in rear:f.material_index=back_slot
 pattern=gear.objects['paint'].data.materials[0].get('paint_pattern')
 # Native donor painted-material labels do not consistently store this key;
 # the caller supplies it explicitly rather than guessing from a name.
 return {'rear_faces':len(rear),'rear_material':back.name,'original_rear':carrier.data.materials[2].name,
 'original_rear_texture':[n.image.name for n in back.node_tree.nodes if n.type=='TEX_IMAGE' and n.image],
 'maximum_uv_projection_distance_metres':maximum_distance,'preserved_donor_materials':sorted(before),
 'front_material_factory':material}

def apply(pattern,gear):
 carrier=gear.carrier;report=correct(gear)
 material=report.pop('front_material_factory')
 if pattern in ('diagonal_white','diagonal_gold'):
  board=gear.objects['board'];data=board.data
  paint=data.uv_layers.get('Vanguard_R125_PaintProjection') or data.uv_layers.new(name='Vanguard_R125_PaintProjection')
  transform=gear.objects['anchor'].matrix_basis
  for i,loop in enumerate(data.loops):
   p=transform@data.vertices[loop.vertex_index].co
   paint.data[i].uv=((p.x+.260509759)/.521019608,(p.z+.815146685)/1.163746745)
  front=material(1,'OriginalKiteDiagonal_'+pattern)
  assert front.get('paint_pattern')==pattern,('Kite painting must be set first',front.get('paint_pattern'),pattern)
  # The donor board has its own UV islands. Retain its neutral surface wear
  # there; projecting the original kite's UV islands onto the front introduced
  # visible seams. Only heraldic painting uses the common physical projection.
  donor=data.materials[0];nt=front.node_tree
  donor_tex=donor.node_tree.nodes['Image Texture']
  wear=nt.nodes.new('ShaderNodeTexImage');wear.name='R141_PreservedDonorWear';wear.image=donor_tex.image
  uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map=next(u.name for u in data.uv_layers if u.active_render)
  nt.links.new(uv.outputs['UV'],wear.inputs['Vector'])
  nt.links.new(wear.outputs['Color'],nt.nodes['R125_TeamTint'].inputs[1])
  nt.links.new(wear.outputs['Color'],nt.nodes['R125_PaintGrain'].inputs[1])
  report['front_wear_texture_preserved']=wear.image.name
  report['continuous_stripe_reference']=continuous_stripes(front,pattern)
  data.materials[0]=front
  # Suppress only the obsolete donor stripe surface, never board/boss/straps.
  previous_refresh=gear.refresh
  def refresh():
   result=previous_refresh();gear.objects['paint'].hide_render=True;return result
  gear.refresh=refresh;gear.refresh()
  report['stripe_projection']='Measured original kite stripe direction/phase/width/color extended continuously beyond donor silhouette; unscaled physical carrier coordinates'
 gear.correction_receipt=report
 return gear

def install(pattern,carrier):
 provider=module('_r141_current_triangle',H.parent/'game_ready_r138/triangle_patterns.py')
 return apply(pattern,provider.install(pattern,carrier))
