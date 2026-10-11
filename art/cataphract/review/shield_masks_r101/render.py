"""All16 native isolated shield masks and actual fixed-art color-response probes."""
from pathlib import Path
import bpy,json,sys,importlib.util,hashlib,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sys.path[:0]=[str(H),str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
from adapter import mask_copy,flat_copy,legacy_copy
path=R/'art/cataphract/review/shield_packages_r100/load.py';sp=importlib.util.spec_from_file_location('cat_current_gear_r100',path);loader=importlib.util.module_from_spec(sp);sp.loader.exec_module(loader)
catpath=path.parent/'catalog.json';cat=json.loads(catpath.read_text(encoding='utf8'));inputs={str(p.relative_to(R)):sha(p) for p in [path,catpath,H/'adapter.py']};rows=[]
for index,v in enumerate(cat['entries']):
 assert sha(R/v['library'])==v['sha256'];bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;carrier=bpy.data.objects.new('Shield_Carrier',None);s.collection.objects.link(carrier);parts=loader.append_variant(v['key'],carrier)['parts']
 meshes={o.name:c.mesh_hash(o) for o in parts};originals={m.name:m for o in parts for m in o.data.materials if m};original_hashes={n:c.material_hash(m) for n,m in originals.items()};slots={(o.name,i):m for o in parts for i,m in enumerate(o.data.materials)}
 masks={};kinds={}
 for n,m in originals.items():masks[n],kinds[n]=mask_copy(m)
 coords=np.vstack([gk.world_mesh(o)[0] for o in parts]);center=Vector(((coords.min(0)+coords.max(0))/2).tolist())
 s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=False;s.cycles.seed=0;s.render.threads=2;s.render.dither_intensity=0;s.render.use_motion_blur=False
 prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
 for dev in prefs.devices:dev.use=dev in gpu
 s.cycles.device='GPU';s.render.resolution_x=192;s.render.resolution_y=256;s.render.resolution_percentage=100;s.render.film_transparent=True;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.view_settings.view_transform='Raw';s.view_settings.look='None'
 world=bpy.data.worlds.new('Mask_world');s.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs['Strength'].default_value=0
 data=bpy.data.cameras.new('Mask_camera');cam=bpy.data.objects.new('Mask_camera',data);s.collection.objects.link(cam);s.camera=cam;data.type='ORTHO';data.ortho_scale=1.35;cam.location=center+Vector((0,-4,.1));cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();views=[];arrays={}
 passes=[('red',(1,0,0)),('blue',(0,0,1)),('green',(0,1,0)),('mask',None),('legacy',None)]
 for label,rgb in passes:
  if label=='legacy':
   # Match R96's native material-tag-to-face-attribute preparation exactly.
   for o in parts:
    marked=[i for i in range(len(o.material_slots)) if slots[o.name,i].get('team_colour')]
    if marked:
     attr=o.data.attributes.get('sprite_team') or o.data.attributes.new('sprite_team','FLOAT','FACE');attr.data.foreach_set('value',np.array([1. if p.material_index in marked else 0. for p in o.data.polygons],dtype=np.float32));o.data.update()
  replacements=masks if label=='mask' else {n:legacy_copy(m) for n,m in originals.items()} if label=='legacy' else {n:flat_copy(m,rgb) for n,m in originals.items()}
  for o in parts:
   for i in range(len(o.material_slots)):o.material_slots[i].link='OBJECT';o.material_slots[i].material=replacements[slots[o.name,i].name]
  dest=W/f'{index:02d}_{label}.png';assert not dest.exists();s.render.filepath=str(dest);bpy.ops.render.render(write_still=True);im=bpy.data.images.load(str(dest),check_existing=False);arrays[label]=np.array(im.pixels[:]).reshape((256,192,4));bpy.data.images.remove(im);views.append({'kind':label,'path':dest.relative_to(R).as_posix(),'sha256':sha(dest)})
 # Restore material pointers. The legacy face prep only writes temporary appended meshes.
 for o in parts:
  for i in range(len(o.material_slots)):o.material_slots[i].link='OBJECT';o.material_slots[i].material=slots[o.name,i];o.data.materials[i]=slots[o.name,i];o.material_slots[i].link='DATA'
 assert all(c.mesh_hash(o)==meshes[o.name] for o in parts);assert all(c.material_hash(m)==original_hashes[n] for n,m in originals.items());assert sha(R/v['library'])==v['sha256']
 mask=arrays['mask'];a=mask[:,:,3];m=mask[:,:,0];delta=np.max(np.abs(arrays['red'][:,:,:3]-arrays['blue'][:,:,:3]),axis=2);core=a>.99;fixed=core&(m<.001);team=core&(m>.999);changed=core&(delta>.03);leak=core&(m<.001)&(delta>.03)
 rows.append({'key':v['key'],'material_mask_routes':kinds,'views':views,'alpha_maximum_difference_vs_flat':float(np.max(np.abs(a-arrays['red'][:,:,3]))),'opaque_fixed_pixels':int(fixed.sum()),'opaque_team_pixels':int(team.sum()),'changed_team_test_pixels':int(changed.sum()),'changed_pixels_missed_by_mask':int(leak.sum()),'fixed_region_maximum_color_response':float(delta[fixed].max()) if fixed.any() else None,'team_region_minimum_color_response':float(delta[team].min()) if team.any() else None,'legacy_mask_maximum_difference':float(np.abs(mask-arrays['legacy']).max()),'geometry_original_material_signatures_and_library_sha_restored':True})
 print('## R101 native mask/color probe',v['key'],flush=True)
assert all(sha(R/p)==d for p,d in inputs.items())
(H/'receipt.json').write_text(json.dumps({'inputs':inputs,'rows':rows,'coverage':'Native 3D shader/face/alpha mask and flat emissive red/blue/green probes at one isolated front view for sixteen current shields. Full actor/material lighting/current depth/all-facing export/game are separate.'},indent=2)+'\n',encoding='utf8')
