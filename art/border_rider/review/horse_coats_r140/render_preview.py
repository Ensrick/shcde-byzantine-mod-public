"""Six existing 3D coats on the current equipped idle, never source/game edits."""
import bpy,sys,json,hashlib,math,time
from pathlib import Path
import numpy as np
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/horse/kenchoo_coats/six_coats_r49'),str(R/'art/hoplite/sprites'),str(R/'art/tools')]
import material_coats as coats,render_sprites as rs,gear_kit as gk
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def positions(values):
 a=np.empty(len(values)*3,dtype='<f4');values.foreach_get('co',a)
 return hashlib.sha256(a.tobytes()).hexdigest()
bank=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_text())
row=next(a for a in bank['actions'] if a['id']=='spear_relaxed');source=R/row['candidate']
assert sha(source)==row['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));sc=bpy.context.scene
sc.frame_set(int(row['source_phases'][0]));bpy.context.view_layer.update()
rest=bpy.data.objects[coats.original.BODY]
body=bpy.data.objects['BR_R89_Display_'+coats.original.BODY]
assert rest.hide_render and not body.hide_render
def topology(o):
 return digest({'faces':[list(p.vertices) for p in o.data.polygons],
 'uv':[list(v.uv) for v in o.data.uv_layers['UVMap'].data],
 'weights':[[(g.group,g.weight) for g in v.groups] for v in o.data.vertices]})
assert topology(rest)==topology(body),'Cannot transfer rest semantic regions to a different mesh'
def protected():
 out={}
 for o in sc.objects:
  if o.type=='MESH':
   out[o.name]=digest({'co':positions(o.data.vertices),
    'topology':topology(o) if o==rest or o==body else [list(p.vertices) for p in o.data.polygons],
    'keys':[(k.name,positions(k.data)) for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else [],
    'matrix':list(map(list,o.matrix_world)),'hidden':o.hide_render})
 return out
before=protected();baseline=rest.data.materials[0]
original_materials=[(o,tuple(o.data.materials)) for o in sc.objects if o.type=='MESH' and o not in (rest,body)]
normal=lambda m:[(s.name,[(l.from_node.name,l.from_socket.identifier) for l in s.links],list(s.default_value) if hasattr(s.default_value,'__len__') else s.default_value) for s in m.node_tree.nodes['Principled BSDF'].inputs if s.name in ('Normal','Metallic','Roughness','Specular Tint')]
normal_before=normal(baseline)
texture_files={p.name:sha(p) for p in coats.original.TEXTURES.glob('*.png')}
cfg=bank['config'];rs.setup_render(cfg,64);rs.setup_lights(cfg,cfg['lighting']['preset'])
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
assert any(d.type=='OPTIX' for d in prefs.devices),'Expected GPU unavailable'
for d in prefs.devices:d.use=d.type=='OPTIX'
sc.cycles.device='GPU';sc.render.threads=2
cam=gk.ensure_camera('R140_Coat_Review');frames=O/'frames';frames.mkdir(exist_ok=True)
views={'front_flank':55.,'rear_flank':-125.};records=[];began=time.time()
for coat in coats.COATS:
 # Fresh seed on every application: the four-coat helper mutates named coat
 # materials, so sharing a previously tinted seed would accumulate changes.
 seed=baseline.copy();seed.name='KenchooCoat_R140_Seed_'+coat
 report=coats.apply_coat(rest,coat,seed)
 body.data.materials[0]=rest.data.materials[0]
 if coat in coats.PARAMETERS:
  # Semantic regions are computed on the preserved native REST mesh, never
  # inferred from the deformed display pose. Vertex/UV/weight ordering checked.
  for name in ('R49_Horse_HairZone','R49_Horse_MuzzleZone','R49_Horse_HoofZone'):
   a=rest.data.attributes[name];b=body.data.attributes.get(name) or body.data.attributes.new(name,'FLOAT','POINT')
   values=np.empty(len(a.data),dtype=np.float32);a.data.foreach_get('value',values);b.data.foreach_set('value',values)
 assert normal(body.data.materials[0])==normal_before,'Normal/roughness/metallic graph changed'
 for view,angle in views.items():
  a=math.radians(angle);e=math.radians(30.)
  direction=Vector((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),-math.sin(e)))
  gk.aim_camera(cam,Vector((0,0,1.65)),direction,5.3)
  dest=frames/(coat+'_'+view+'.png');gk.render_png(cam,dest,(800,800))
  records.append({'coat':coat,'view':view,'file':dest.relative_to(O).as_posix(),'sha256':sha(dest)})
 assert protected()==before,'Protected geometry/poses/visibility changed'
 assert all(tuple(o.data.materials)==m for o,m in original_materials),'Other materials changed'
 assert sha(source)==row['candidate_sha256']
 print('## R140',coat,'two current-model views',round(time.time()-began,1),'seconds',flush=True)
 report['frozen_display_body']=body.name
 (O/'_work').mkdir(exist_ok=True)
 (O/'_work'/(coat+'_material.json')).write_text(json.dumps(report,indent=2)+'\n')
assert texture_files=={p.name:sha(p) for p in coats.original.TEXTURES.glob('*.png')}
manifest={'schema':'border-rider-current-six-coat-review/1','source':row['candidate'],'source_sha256':row['candidate_sha256'],
 'action':row['id'],'frame':row['source_phases'][0],'coats':list(coats.COATS),'render_script_sha256':sha(__file__),
 'material_recipe_sha256':sha(Path(coats.__file__)),'four_coat_recipe_sha256':sha(Path(coats.original.__file__)),
 'texture_files_sha256':texture_files,'views':views,'camera_elevation_degrees':30,'orthographic_scale_m':5.3,'camera_target_m':[0,0,1.65],
 'lighting':cfg['lighting']['preset'],'render_samples':64,'resolution':[800,800],
 'protected_meshes':len(before),'protected_mesh_state_sha256':digest(before),'rest_display_topology_uv_weights_match':True,
 'all_other_material_slots_unchanged':True,'normal_roughness_metallic_specular_tint_unchanged':True,
 'source_textures_unchanged':True,'source_scene_unchanged':True,'frames':records,
 'scope':'Material-only static appearance review on current equipped model; no animation, sprites, runtime pool or installation changes',
 'author_review':'pending','installed':False}
(O/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('## R140 COMPLETE',len(records),'native renders; source/game unchanged',flush=True)
