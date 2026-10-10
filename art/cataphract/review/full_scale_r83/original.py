"""Preserve and preview the entire original human-authored scale armor asset."""
from pathlib import Path
import bpy,sys,json,math,hashlib
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';W.mkdir(exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
asset=R/'art/fire_siphoner/_source/fantasy_scaled_armor/source/model/model/model.dae'
assert sha(asset)=='06536b6e720813767393fde84b096718cf3a69cfd976cb71126e0d7bc128dc5f'
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.wm.collada_import(filepath=str(asset))
parts=[o for o in bpy.data.objects if o.type=='MESH'];assert {o.name for o in parts}=={'Torso','boots','Helm'}
tex=R/'art/fire_siphoner/_source/fantasy_scaled_armor/textures';rows=[]
for o in parts:
 key={'Torso':'Armor001','boots':'boots','Helm':'Box002'}[o.name]
 m=bpy.data.materials.new('Original_'+key+'_PBR');m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF');maps={}
 for kind,socket in [('albedo','Base Color'),('metallic','Metallic'),('roughness','Roughness'),('normal','Normal')]:
  f=next(tex.glob(key+'_'+kind+'.*'));im=bpy.data.images.load(str(f),check_existing=True)
  if kind!='albedo':im.colorspace_settings.name='Non-Color'
  im.pack();t=n.new('ShaderNodeTexImage');t.image=im;t.label=kind
  if kind=='normal':b=n.new('ShaderNodeNormalMap');l.new(t.outputs['Color'],b.inputs['Color']);l.new(b.outputs['Normal'],p.inputs[socket])
  else:l.new(t.outputs['Color'],p.inputs[socket])
  maps[kind]={'path':f.relative_to(R).as_posix(),'sha256':sha(f)}
 o.data.materials.clear();o.data.materials.append(m)
 for f in o.data.polygons:f.material_index=0
 o.matrix_world=Matrix.Translation((0,0,1))@Matrix.Rotation(math.pi,4,'Z')@Matrix.Diagonal((100,100,100,1))@o.matrix_world
 rows.append({'object':o.name,'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'matrix':[list(v) for v in o.matrix_world],'textures':maps})
dest=W/'Nordwar_Full_Original_Scale_Armor.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);cam=gk.ensure_camera('Original armor review')
for name,d in [('original_front',(0,1,-.15)),('original_back',(0,-1,-.15)),('original_side',(-1,0,-.15)),('original_threequarter',(-.7,1,-.15))]:
 gk.aim_camera(cam,(0,0,1),d,2.35);gk.render_png(cam,H/(name+'.png'),(720,960));print('## rendered',name,flush=True)
(H/'original_receipt.json').write_text(json.dumps({'source':asset.relative_to(R).as_posix(),'source_sha256':sha(asset),'scene':dest.relative_to(R).as_posix(),'scene_sha256':sha(dest),'parts':rows,'coverage':'All three original meshes and all components retained. Only object unit scale, orientation, translation and PBR texture wiring changed; vertex coordinates/faces/UV remain original. No Vanguard geometry used.','status':'Original source review, not mounted fit or animation'},indent=2)+'\n',encoding='utf-8')
