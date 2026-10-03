"""Actual source plate calibration and a separate horse shader/UV overlay."""
from pathlib import Path
import bpy,numpy as np,json,hashlib

UV_NAME='Varangian_Lamellar_Meters_R4'
MAT_NAME='Cataphract_Varangian_Steel_Lamellae_R4'

def geometry(ob):
 return hashlib.sha256(json.dumps({'co':[list(v.co) for v in ob.data.vertices],
  'faces':[list(p.vertices) for p in ob.data.polygons],
  'uv':{l.name:[list(x.uv) for x in l.data] for l in ob.data.uv_layers if l.name!=UV_NAME},
  'weights':[[[g.group,g.weight] for g in v.groups] for v in ob.data.vertices],
  'groups':[g.name for g in ob.vertex_groups],'material_indices':[p.material_index for p in ob.data.polygons]},sort_keys=True).encode()).hexdigest()

def calibrate(source,box):
 """Map pixel-space traces onto the untouched source's actual UV triangles."""
 with bpy.data.libraries.load(str(source),link=False) as (src,dst):dst.objects=['Torso']
 ob=dst.objects[0];me=ob.data;me.calc_loop_triangles();layer=me.uv_layers.active
 inds=np.array([list(t.vertices) for t in me.loop_triangles])
 uv=np.array([[list(layer.data[k].uv) for k in t.loops] for t in me.loop_triangles])
 # An appended but unlinked object has no evaluated dependency-graph world
 # transform. This source is unparented; its saved local basis carries the
 # import scale and must be used explicitly for correct source dimensions.
 assert ob.parent is None,'Unexpected original source hierarchy'
 co=np.array([list(ob.matrix_basis@v.co) for v in me.vertices])*90
 a=uv[:,0];v0=uv[:,1]-a;v1=uv[:,2]-a
 den=v0[:,0]*v1[:,1]-v1[:,0]*v0[:,1]
 safe=np.abs(den)>1e-12
 def at(x,y):
  q=np.array((x/4096,1-y/4096));d=q-a
  u=np.divide(d[:,0]*v1[:,1]-d[:,1]*v1[:,0],den,out=np.full(len(den),-1.),where=safe)
  v=np.divide(v0[:,0]*d[:,1]-v0[:,1]*d[:,0],den,out=np.full(len(den),-1.),where=safe)
  hit=np.where(safe&(u>=-1e-6)&(v>=-1e-6)&(u+v<=1.000001))[0]
  assert len(hit)>0,('UV calibration missed original metal',x,y)
  k=hit[0];return co[inds[k,0]]*(1-u[k]-v[k])+co[inds[k,1]]*u[k]+co[inds[k,2]]*v[k]
 x0,y0,x1,y1=box
 paths={
  'across':np.array([at(x,(y0+y1)/2) for x in np.linspace(x0+.5,x1-.5,129)]),
  'vertical':np.array([at((x0+x1)/2,y) for y in np.linspace(y0+.5,y1-.5,129)])}
 sizes={k:float(np.linalg.norm(np.diff(p,axis=0),axis=1).sum()) for k,p in paths.items()}
 assert .08<sizes['across']<.6 and .05<sizes['vertical']<.5,sizes
 bpy.data.objects.remove(ob,do_unlink=True)
 return {'tile_width_m':sizes['across'],'tile_height_m':sizes['vertical'],
         'lamella_width_m':sizes['across']/8,'row_height_m':sizes['vertical']/2,
         'method':'129 samples each across and vertically through the original crop mapped barycentrically onto its original UV triangles, at original preparation scale 90'}

def metric_uv(ob,rows,cols,reverse,cal):
 assert len(ob.data.vertices)==rows*cols,(ob.name,len(ob.data.vertices),rows,cols)
 assert ob.data.uv_layers.get(UV_NAME) is None,'Already fitted; start from immutable source'
 points=np.array([list(ob.matrix_world@v.co) for v in ob.data.vertices]).reshape(rows,cols,3)
 across=np.c_[np.zeros(rows),np.cumsum(np.linalg.norm(np.diff(points,axis=1),axis=2),axis=1)]
 vertical=np.vstack((np.zeros(cols),np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=2),axis=0)))
 # Center each contour's phase while keeping real local arc length. Row density
 # is also local distance, rather than one arbitrary normalized repeat count.
 across+=(np.median(across[:,-1])-across[:,-1])[:,None]*.5
 if reverse:vertical=vertical[-1]-vertical
 uv=np.stack((across/cal['tile_width_m'],vertical/cal['tile_height_m']),axis=2).reshape(-1,2)
 layer=ob.data.uv_layers.new(name=UV_NAME)
 for p in ob.data.polygons:
  for li in p.loop_indices:layer.data[li].uv=uv[ob.data.loops[li].vertex_index]
 return {'vertices':rows*cols,'loops':len(layer.data),'uv_min':uv.min(0).tolist(),'uv_max':uv.max(0).tolist(),
  'visible_selected_faces':len(ob.data.polygons),'rows':rows,'columns':cols,'vertical_reverse':reverse}

def original_uv_mapping(ob,rows,cols,reverse,cal):
 """Shader-only repeat factors; do not invalidate the fitted mesh's UV data."""
 assert len(ob.data.vertices)==rows*cols
 layer=ob.data.uv_layers.active;uv=np.full((rows*cols,2),np.nan)
 for p in ob.data.polygons:
  for li in p.loop_indices:
   i=ob.data.loops[li].vertex_index;value=np.array(layer.data[li].uv)
   if np.isfinite(uv[i]).all():assert np.max(abs(uv[i]-value))<1e-6
   uv[i]=value
 used=np.isfinite(uv[:,0]).reshape(rows,cols)
 points=np.array([list(ob.matrix_world@v.co) for v in ob.data.vertices]).reshape(rows,cols,3)
 uv=uv.reshape(rows,cols,2)
 arc=np.linalg.norm(np.diff(points,axis=1),axis=2)
 du=abs(np.diff(uv[:,:,0],axis=1));valid=used[:,1:]&used[:,:-1]&(du>1e-8)
 if rows==33:
  valid[:15]=False # Reference full lower flank contours, below upper dome.
 assert valid.sum()>100
 across=float(arc[valid].sum()/du[valid].sum())
 distances=np.linalg.norm(np.diff(points,axis=0),axis=2)
 dv=abs(np.diff(uv[:,:,1],axis=0));valid_v=used[1:]&used[:-1]&(dv>1e-8)
 assert valid_v.sum()>100
 vertical=float(distances[valid_v].sum()/dv[valid_v].sum())
 # The neck's original V runs from chest to head, while body and head V run
 # from their lower edge upward already. No geometry or UV rotation required.
 return {'uv_map':layer.name,'selected_faces':len(ob.data.polygons),
 'horizontal_edge_samples':int(valid.sum()),'vertical_edge_samples':int(valid_v.sum()),
 'meters_per_U':across,'meters_per_V':vertical,
 'repeat_scale':[across/cal['tile_width_m'],vertical/cal['tile_height_m'],1.],
 'method':'Original UVs, reference flank contours for body; average local edge lengths for neck/head. Constant shader scales, not uniform physical density at every curved point.'}

def steel_shader(tile_dir,mapping=None,suffix=''):
 base=bpy.data.materials['varangian_armour_torso_gold_trim'];mat=base.copy();mat.name=MAT_NAME+suffix
 nt=mat.node_tree;uv=nt.nodes.new('ShaderNodeUVMap');uv.name='Original fitted horse UVs';uv.uv_map=mapping['uv_map'] if mapping else UV_NAME
 scale=nt.nodes.new('ShaderNodeVectorMath');scale.operation='MULTIPLY';scale.name='Source calibrated plate repeats'
 scale.inputs[1].default_value=mapping['repeat_scale'] if mapping else (1,1,1)
 nt.links.new(uv.outputs['UV'],scale.inputs[0])
 report=[]
 for node in nt.nodes:
  if node.type=='TEX_IMAGE':
   kind=next((k for k in ('albedo','metallic','roughness','normal') if k in node.image.name.lower()),None)
   assert kind,node.image.name
   image=bpy.data.images.load(str(tile_dir/(kind+'.png')),check_existing=True);image.name='Nordwar_Horse_Lamellar_'+kind+'_R4'
   image.colorspace_settings.name='sRGB' if kind=='albedo' else 'Non-Color';image.pack()
   node.image=image;node.extension='REPEAT';node.interpolation='Linear';nt.links.new(scale.outputs['Vector'],node.inputs['Vector'])
   report.append({'node':node.name,'kind':kind,'image':image.name})
  elif node.type=='NORMAL_MAP':node.uv_map=uv.uv_map
 assert {v['kind'] for v in report}=={'albedo','metallic','roughness','normal'},report
 mat['texture_source']='nordwar Viking lamellar armor, original source metal crop'
 mat['team_colour']=False;mat['horse_lamellar_pattern']='varangian-r4'
 return mat,{'name':mat.name,'cloned_from':base.name,'texture_nodes':report,
             'mapping':mapping,'metal_roughness_normal_graph':'unchanged Varangian shader graph; only texture/vector inputs changed'}
