from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c,render_sprites as rs
rec=json.loads((H/'medium_d_receipt.json').read_text());p=R/rec['candidate'];assert c.sha(p)==rec['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU';cam=gk.ensure_camera('R105 whole action camera');rows=[]
old=json.loads((H.parent/'current_shield_lance_r103/render_receipt.json').read_text());cams=old['cameras']
for view,v in cams.items():
 gk.aim_camera(cam,v['target'],v['direction'],v['ortho']*1.08)
 for f in (range(100) if view=='quarter' else range(0,101,4)):
  s.frame_set(f);bpy.context.view_layer.update();dest=W/'medium_action'/view/f'p{f:03d}.png';assert not dest.exists();dest.parent.mkdir(parents=True,exist_ok=True);gk.render_png(cam,dest,(640,640));rows.append({'path':dest.relative_to(R).as_posix(),'sha256':c.sha(dest),'frame':f,'view':view})
 print('## R105D complete native corrected action',view,flush=True)
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in rec['original_meshes'].items() if n not in rec['declared_changed_meshes']);assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in rec['declared_changed_meshes'].items());assert all(c.material_hash(bpy.data.materials[n])==v for n,v in rec['original_materials'].items())
(H/'medium_action_render.json').write_text(json.dumps({'files':rows,'candidate_sha256':rec['candidate_sha256'],'source_sha256':rec['source_sha256'],'complete_action_seconds':2.5,'source_fps':40,'quarter_native_frame_count':100,'other_views':'26 phases including endpoint recovery,0..100 steps4','cameras':cams,'actor_unturned':True,'native_materials':True,'single_finish':True},indent=2)+'\n')
