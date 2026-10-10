"""Real isolated gear beauty/mask render for all nine triangular paintings.

No actor, scene-source save, game write or desktop. Neutral beauty plus actual
model mask can be composited with the same native red palette as unit reviews.
"""
import argparse,sys,json,hashlib,math
from pathlib import Path
import bpy
from mathutils import Vector

H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(H),str(H.parent/'game_ready_r135'),str(R/'art/hoplite/sprites')]
import triangle_patterns as tri,resources,render_sprites as rs
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--keys',default='all');a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);O=a.out;O.mkdir(parents=True,exist_ok=False)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());catalog=json.loads((R/'art/cataphract/shields/catalog.json').read_text());rows=[]
for key in tri.SUPPORTED if a.keys=='all' else a.keys.split(','):
 assert key in tri.SUPPORTED
 resources.require(O,minimum_commit=8*2**30,minimum_disk=2**30)
 donor=key if key in tri.base.SUPPORTED else 'cross_bs_gold';entry=next(x for x in catalog['entries'] if x['key']=='long_kite/'+donor);path=R/entry['library']
 assert hashlib.sha256(path.read_bytes()).hexdigest()==entry['library_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(path));assert len(bpy.data.objects)==3
 objects={role:bpy.data.objects[name] for role,name in entry['objects'].items()}
 # These are asset libraries with an empty scene, not linked review scenes.
 for ob in objects.values():
  assert not ob.users_collection
  bpy.context.scene.collection.objects.link(ob)
 loader=tri.module('_r138_review_loader',R/'art/cataphract/shields/load.py');loader.tint_variant(objects,None);tri.base.material_gain(objects)
 receipt=tri.paint_extra(objects,key) if key not in tri.base.SUPPORTED else {'originalNativePaint':True}
 # Present mounted gear in the approved carrier coordinate system, not stretched.
 objects['anchor'].matrix_basis=tri.Matrix(tri.base.approved_fit()['carrier_local_matrix'])
 scene=bpy.context.scene;rs.setup_render(cfg,16);scene.render.resolution_x=384;scene.render.resolution_y=512;scene.render.resolution_percentage=100
 scene.cycles.device='GPU';prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='CUDA';prefs.get_devices()
 for dev in prefs.devices:dev.use=dev.type=='CUDA'
 assert any(dev.use for dev in prefs.devices)
 rs.setup_lights(cfg,cfg['lighting']['preset']);scene.render.film_transparent=True
 camera=bpy.data.objects.new('R138_Gear_Camera',bpy.data.cameras.new('R138_Gear_Camera'));scene.collection.objects.link(camera);scene.camera=camera
 camera.data.type='ORTHO';camera.data.ortho_scale=1.40;camera.data.lens=50
 center=Vector((0,-.05,-.232865855))
 for view,degree in [('front',0),('quarter',30),('edge',65)]:
  angle=math.radians(degree);camera.location=center+Vector((3*math.sin(angle),3*math.cos(angle),.10));camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler()
  rs.set_view(scene,'Standard','None');beauty=O/(key+'_'+view+'.png');scene.render.filepath=str(beauty);bpy.ops.render.render(write_still=True)
  visible=[objects['board'],objects['paint']];indices={ob.data:tuple(f.material_index for f in ob.data.polygons) for ob in visible};saved=tri.apply_mask(visible)
  rs.set_view(scene,'Raw','None');mask=O/(key+'_'+view+'_m.png');scene.render.filepath=str(mask);bpy.ops.render.render(write_still=True)
  tri.base.module('_r138_review_restore',H.parent/'appearance_r125/material_adapter.py').restore_mask(saved)
  assert all(tuple(f.material_index for f in mesh.polygons)==value for mesh,value in indices.items())
  rows.append({'key':key,'view':view,'beauty':beauty.name,'mask':mask.name,'librarySHA256':entry['library_sha256'],'layout':receipt})
 print('REVIEW_COMPLETE',key,flush=True)
(O/'review.json').write_text(json.dumps({'scope':'Actual gear only; 27 views with 3D masks. No full actor/action fitting or installed acceptance.','palette':[.800,.109,.219],'maskStrength':.94,'rows':rows,'sourceSHA256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'adapterSHA256':hashlib.sha256((H/'triangle_patterns.py').read_bytes()).hexdigest()},indent=2)+'\n')
