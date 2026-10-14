"""23 exact native gear libraries, lit neutral and preserved-alpha model masks."""
from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(H),str(H.parent/'relaxed_idle_r109'),str(R/'art/hoplite/sprites')]
import native as n,render_sprites as rs
from helpers import neutral_copy,mask_copy
case=n.read(H/'case.json');cfg=n.read(R/'art/hoplite/sprites/sprite_config.json');rows=[]
for index,v in enumerate(case['shields']):
 assert n.sha(R/v['library'])==v['sha256'];bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
 with bpy.data.libraries.load(str(R/v['library']),link=False) as (src,dst):dst.objects=list(src.objects)
 for o in dst.objects:s.collection.objects.link(o);o.hide_render=False;o.hide_viewport=False;o.hide_set(False)
 parts=[o for o in dst.objects if o.type=='MESH'];assert len(parts)>=2
 bpy.context.view_layer.update();meshes={o.name:n.c.mesh_hash(o) for o in parts};originals={m.name:m for o in parts for m in [slot.material for slot in o.material_slots] if m}
 graphs={name:n.graph(m) for name,m in originals.items()};slots={(o.name,i):slot.material for o in parts for i,slot in enumerate(o.material_slots)}
 neutral={name:neutral_copy(m) for name,m in originals.items()};masks={};routes={}
 for name,m in originals.items():masks[name],routes[name]=mask_copy(m)
 coords=np.vstack([n.gk.world_mesh(o)[0] for o in parts]);center=((coords.min(0)+coords.max(0))/2).tolist()
 rs.setup_render(cfg,32);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2;s.cycles.use_denoising=False;s.cycles.seed=0;s.render.dither_intensity=0;s.render.use_motion_blur=False
 prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
 for d in prefs.devices:d.use=d==gpu[0]
 s.cycles.device='GPU';cam=n.gk.ensure_camera('R113 native shield palette');n.gk.aim_camera(cam,center,(0,1,-.025),1.35)
 views=[]
 for label,materials in [('beauty',neutral),('mask',masks)]:
  rs.set_view(s,'Standard' if label=='beauty' else 'Raw','None')
  for o in parts:
   for i,slot in enumerate(o.material_slots):slot.link='OBJECT';slot.material=materials[slots[o.name,i].name]
  path=W/'shields'/f'{index:02d}_{label}.png';path.parent.mkdir(parents=True,exist_ok=True);assert not path.exists();n.gk.render_png(cam,path,(320,400));views.append({'kind':label,'path':path.relative_to(R).as_posix(),'sha256':n.sha(path)})
 assert all(n.c.mesh_hash(o)==meshes[o.name] for o in parts);assert all(n.graph(m)==graphs[name] for name,m in originals.items());assert n.sha(R/v['library'])==v['sha256']
 rows.append({'key':v['key'],'kind':v['kind'],'source_sha256':v['sha256'],'material_mask_routes':routes,'views':views,'original_geometry_UVs_weights_shaders_and_library_unchanged':True,'physical_bounds_m':[coords.min(0).tolist(),coords.max(0).tolist()]})
 print('## R113 native shield beauty/mask',index,v['key'],flush=True)
(H/'shield_render_receipt.json').write_text(json.dumps({'rows':rows,'neutral':.67,'team_depth':.56,'camera':'Fixed1.35m orthographic, source outward front; relative shield sizes retained.','method':'Native Cycles32/Hoplite lights, original worn PBR/UVs. Mask from native authored shader/face/texture-alpha eligibility via R101; no painted or RGB-threshold masks. All tint/mask work on temporary material copies; no saved scene.'},indent=2)+'\n',encoding='utf8')
