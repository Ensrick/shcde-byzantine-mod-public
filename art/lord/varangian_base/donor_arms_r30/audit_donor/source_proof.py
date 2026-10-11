"""Native read-only diagnostic renders of actual source scale-arm components."""
import bpy,sys,json,hashlib,math
from pathlib import Path
from mathutils import Vector,Matrix
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
asset=repo/'art/fire_siphoner/_source/fantasy_scaled_armor/source/model/model/model.dae'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(asset)=='06536b6e720813767393fde84b096718cf3a69cfd976cb71126e0d7bc128dc5f'
source_lord=Path(bpy.data.filepath);lord_hash=sha(source_lord)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.wm.collada_import(filepath=str(asset))
donor=bpy.data.objects['Torso'];assert len(donor.data.vertices)==5994
cs=next(x for x in json.loads((repo/'art/fire_siphoner/carry_candidate/scaled_inventory.json').read_text()) if x['name']=='Torso')['components']
selections={
 'Shoulder_plates':dict(components=[9,10,24,25,30,31],rgb=(.50,.32,.025)),
 'Upper_arm_scales':dict(components=[11,12],rgb=(.42,.025,.025)),
 'Forearm_under_sleeves':dict(components=[7,8],rgb=(.025,.17,.46)),
}
def mat(name,rgb):
 m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*rgb,1);p.inputs['Roughness'].default_value=.7;return m
donor.data.materials.clear();donor.data.materials.append(mat('Unselected donor outfit',(.12,.12,.12)))
for label,record in selections.items():
 donor.data.materials.append(mat(label,record['rgb']));slot=len(donor.data.materials)-1;ids={v for i in record['components'] for v in cs[i]['ids']}
 fs=[p for p in donor.data.polygons if set(p.vertices).issubset(ids)]
 assert len(fs)>100,(label,len(fs))
 for f in fs:f.material_index=slot
 record['vertices']=len(ids);record['faces']=len(fs)
 record['source_vertex_ids']=sorted(ids)
for o in bpy.data.objects:
 if o.type=='MESH':o.hide_render=o!=donor
 if o==donor:o.matrix_world=Matrix.Translation((0,0,.9))@Matrix.Rotation(math.pi,4,'Z')@Matrix.Diagonal((90,90,90,1))@o.matrix_world
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,4);rs.setup_lights(cfg,cfg['lighting']['preset'])
bpy.context.scene.render.threads_mode='FIXED';bpy.context.scene.render.threads=2
camera=gk.ensure_camera('R30 source anatomy proof');camera.data.ortho_scale=1.72
target=Vector((0,0,1.17));views={}
for name,d in [('front',(0,-4,.25)),('side',(4,0,.25)),('rear',(0,4,.25))]:
 camera.location=target+Vector(d);camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
 p=out/(name+'.png');gk.render_png(camera,p,(700,720));views[name]=dict(path=str(p),sha256=sha(p));print('## Source arm anatomy',name,flush=True)
assert sha(asset)=='06536b6e720813767393fde84b096718cf3a69cfd976cb71126e0d7bc128dc5f' and sha(source_lord)==lord_hash
(out/'source_proof.json').write_text(json.dumps(dict(status='READ-ONLY ORIGINAL DONOR ANATOMY DIAGNOSTIC',asset=str(asset),sha256=sha(asset),selections=selections,views=views,scope='Original DAE parts at uniform90 preview scale, turned piZ from verified source+Y to Lord-Y. Diagnostic colored materials identify actual original connected components only. No saved donor/Lord scene changes; no fitted model or acceptance.'),indent=2),encoding='utf-8')
