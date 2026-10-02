"""Read-only Downloads gear review. Original files and all unit scenes stay untouched."""
import sys,json,math,hashlib,re
from pathlib import Path
import bpy
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;ART=HERE.parents[1];sys.path.insert(0,str(ART/'hoplite/sprites'))
import render_sprites as rs
CFG=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text())
ROWS=json.loads((HERE/'inventory.json').read_text());OUT=HERE/'_work/renders';OUT.mkdir(parents=True,exist_ok=True)
REPORT=json.loads((HERE/'render_manifest.json').read_text()) if (HERE/'render_manifest.json').exists() else []
IDS=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if IDS:ROWS=[r for r in ROWS if r['id'] in IDS]

def clear():
 for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
 for group in (bpy.data.meshes,bpy.data.materials,bpy.data.images):
  for b in list(group):
   if not b.users:group.remove(b)

def load(record):
 paths=sorted(record['models'],key=lambda p:({'.blend':0,'.fbx':1,'.obj':2,'.dae':3,'.glb':4}.get(Path(p).suffix.lower(),8),len(p)))
 path=Path(paths[0]);kind=path.suffix.lower()
 if kind=='.blend':
  with bpy.data.libraries.load(str(path),link=False) as (src,dst):dst.objects=list(src.objects)
  for o in dst.objects:
   if o is not None:bpy.context.scene.collection.objects.link(o)
 elif kind=='.fbx':bpy.ops.import_scene.fbx(filepath=str(path))
 elif kind=='.obj':bpy.ops.wm.obj_import(filepath=str(path))
 elif kind=='.dae':bpy.ops.wm.collada_import(filepath=str(path))
 else:bpy.ops.import_scene.gltf(filepath=str(path))
 root=Path(record['root']);textures=[p for p in root.rglob('*') if p.suffix.lower() in ('.png','.jpg','.jpeg','.tga') and 'textures' in p.parts]
 fixes=[];missing=[]
 active_mats={slot.material for o in bpy.data.objects if o.type=='MESH' for slot in o.material_slots if slot.material}
 active_images={n.image for mat in active_mats if mat.use_nodes for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image}
 for im in active_images:
  if im.source!='FILE' or im.packed_file:continue
  if Path(bpy.path.abspath(im.filepath)).is_file():continue
  name=Path(im.filepath.replace('\\','/')).name.lower();found=next((p for p in textures if p.name.lower()==name),None)
  if not found and record['id']=='S2':
   suffix=name.replace('vikingshield_','');found=next((p for p in textures if p.name.lower().endswith('_'+suffix)),None)
  if found:
   im.filepath=str(found);im.reload();fixes.append({'image':im.name,'file':str(found)})
  else:missing.append({'image':im.name,'path':im.filepath})
 # FBX/OBJ interchange often omits the PBR links present on the source page.
 # Use only the original supplied maps, matched to each material's prefix.
 def clean(s):return re.sub('[^a-z0-9]','',s.lower())
 mats={slot.material for o in bpy.data.objects if o.type=='MESH' for slot in o.material_slots if slot.material}
 for mat in mats:
  mat.use_nodes=True;bs=next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
  if bs is None:continue
  nt=mat.node_tree;name=clean(mat.name)
  subset=[p for p in textures if clean(p.stem).startswith(name) or (len(clean(p.stem).split('mat')[0])>3 and name.startswith(clean(p.stem).split('mat')[0]))]
  exact=[p for p in textures if clean(p.stem.rsplit('_',1)[0])==name]
  if exact:subset=exact
  if record['id'] in ('H2','H3'):subset=textures
  def find(tags):return next((p for p in subset if any(t in clean(p.stem) for t in tags)),None)
  for target,tags in [('Base Color',('basecolor','albedo','diffuse')),('Metallic',('metallic','metalness')),('Roughness',('roughness',)),('Alpha',('opacity',))]:
   if bs.inputs[target].is_linked:continue
   found=find(tags)
   if not found:continue
   node=nt.nodes.new('ShaderNodeTexImage');node.image=bpy.data.images.load(str(found),check_existing=True)
   if target!='Base Color':node.image.colorspace_settings.name='Non-Color'
   nt.links.new(node.outputs['Color'],bs.inputs[target]);fixes.append({'material':mat.name,'map':target,'file':str(found)})
  if not bs.inputs['Normal'].is_linked:
   found=find(('normalopengl','normalgl','normal'))
   if found:
    node=nt.nodes.new('ShaderNodeTexImage');node.image=bpy.data.images.load(str(found),check_existing=True);node.image.colorspace_settings.name='Non-Color';normal=nt.nodes.new('ShaderNodeNormalMap')
    if 'directx' in found.name.lower():
     split=nt.nodes.new('ShaderNodeSeparateColor');combine=nt.nodes.new('ShaderNodeCombineColor');invert=nt.nodes.new('ShaderNodeMath');invert.operation='SUBTRACT';invert.inputs[0].default_value=1
     nt.links.new(node.outputs['Color'],split.inputs['Color']);nt.links.new(split.outputs['Red'],combine.inputs['Red']);nt.links.new(split.outputs['Green'],invert.inputs[1]);nt.links.new(invert.outputs[0],combine.inputs['Green']);nt.links.new(split.outputs['Blue'],combine.inputs['Blue']);nt.links.new(combine.outputs['Color'],normal.inputs['Color'])
    else:nt.links.new(node.outputs['Color'],normal.inputs['Color'])
    nt.links.new(normal.outputs['Normal'],bs.inputs['Normal']);fixes.append({'material':mat.name,'map':'Normal','file':str(found)})
 return path,fixes,missing

def bounds(meshes):
 bpy.context.view_layer.update();pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
 lo=Vector(tuple(min(p[k] for p in pts) for k in range(3)));hi=Vector(tuple(max(p[k] for p in pts) for k in range(3)));return lo,hi

def render_group(key,meshes,views=None,framing_meshes=None):
 # Normalize display size only. All mesh/UV data is the imported original.
 lo,hi=bounds(framing_meshes or meshes);center=(lo+hi)/2;span=max(hi-lo);assert span>0
 D=Matrix.Translation((0,0,1))@Matrix.Diagonal((1/span,1/span,1/span,1))@Matrix.Translation(-center)
 saved={o:o.matrix_world.copy() for o in bpy.data.objects if o.type not in ('CAMERA','LIGHT')}
 for o,m in saved.items():
  if not o.parent:o.matrix_world=D@m
 for o in bpy.data.objects:
  if o.type=='MESH':o.hide_render=o not in meshes
 bpy.context.view_layer.update();rs.setup_render(CFG,12);rs.setup_lights(CFG,CFG['lighting']['preset'])
 sc=bpy.context.scene;sc.render.threads=2;sc.render.resolution_x=sc.render.resolution_y=560;sc.render.resolution_percentage=100
 cam=bpy.data.objects.new('GearReviewCamera',bpy.data.cameras.new('GearReviewCamera'));sc.collection.objects.link(cam);cam.data.type='ORTHO';cam.data.ortho_scale=1.32;sc.camera=cam
 if views is None:
  views=[('A',(0,-1,.12)),('B',(1,-1,.25))]
  if key.startswith('H4'):views=[('A',(-1,0,.12)),('B',(-1,-1,.25))]
 for view,d in views:
  cam.location=Vector((0,0,1))+Vector(d).normalized()*4;cam.rotation_euler=(Vector((0,0,1))-cam.location).to_track_quat('-Z','Y').to_euler();sc.render.filepath=str(OUT/f'{key}_{view}.png');bpy.ops.render.render(write_still=True)
 for o,m in saved.items():
  if not o.parent:o.matrix_world=m
 bpy.data.objects.remove(cam,do_unlink=True)
 print('## rendered',key,[o.name for o in meshes],flush=True)
 return {'id':key,'objects':[o.name for o in meshes],'native_bounds':[list(lo),list(hi)],'independently_normalized':True}

def main():
 global REPORT
 for record in ROWS:
  clear();before=hashlib.sha256(Path(record['download']).read_bytes()).hexdigest();assert before==record['sha256']
  path,fixes,missing=load(record);allmesh=[o for o in bpy.data.objects if o.type=='MESH'];assert allmesh
  if record['id']=='H2':
   main=bpy.data.objects['helmet_lp'];lo,hi=bounds([main]);pad=(hi-lo)*.1
   allmesh=[o for o in allmesh if all(lo[k]-pad[k]<=((bounds([o])[0]+bounds([o])[1])/2)[k]<=hi[k]+pad[k] for k in range(3))]
  details={'id':record['id'],'selected_source':str(path),'meshes':[{'name':o.name,'vertices':len(o.data.vertices),'materials':[s.material.name if s.material else None for s in o.material_slots]} for o in allmesh],'texture_relinks':fixes,'unresolved_images':missing,'views':[]}
  if record['id']=='H6':
   helm=[o for o in allmesh if 'helm' in o.name.lower()];shield=[o for o in allmesh if 'shield' in o.name.lower()]
   details['views'].append(render_group('H6',helm or allmesh))
   if shield:details['views'].append(render_group('S3',shield))
  elif record['id']=='S1':
   details['views'].append(render_group('S1_pack',allmesh))
   for i,o in enumerate(allmesh):
    if len(o.data.vertices)>30:details['views'].append(render_group(f'S1_{i+1}',[o]))
  else:details['views'].append(render_group(record['id'],allmesh))
  assert hashlib.sha256(Path(record['download']).read_bytes()).hexdigest()==before
  REPORT=[r for r in REPORT if r['id']!=record['id']];REPORT.append(details);(HERE/'render_manifest.json').write_text(json.dumps(REPORT,indent=2),encoding='utf-8')
 print('## asset review complete',flush=True)

if __name__=="__main__":main()
