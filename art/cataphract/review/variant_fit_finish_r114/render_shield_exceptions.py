"""All23 native Black-depth shields; dedicated 3D Yellow white heraldry copies."""
from pathlib import Path
import bpy,sys,json,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(H),str(H.parent/'relaxed_idle_r109'),str(R/'art/hoplite/sprites')]
import native as n,render_sprites as rs
from materials import team_depth_copy,yellow_white_paint,mask_copy
case=n.read(H/'case.json');cfg=n.read(R/'art/hoplite/sprites/sprite_config.json');rows=[]
gold_keys={'chevrons_gold','diagonal_gold','chi_rho_gold','cross_bs_gold','four_discs_gold','chi_rho','tetragrammatic_cross','four_discs_cross','scalloped_star'}
for index,v in enumerate(case['shields']):
 assert n.sha(R/v['library'])==v['sha256'];bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
 with bpy.data.libraries.load(str(R/v['library']),link=False)as(_,dst):dst.objects=list(_.objects)
 for o in dst.objects:s.collection.objects.link(o);o.hide_render=False;o.hide_viewport=False;o.hide_set(False)
 parts=[o for o in dst.objects if o.type=='MESH'];assert len(parts)>=2;bpy.context.view_layer.update();mesh={o.name:n.c.mesh_hash(o)for o in parts}
 original={m.name:m for o in parts for m in[o.material for o in o.material_slots]if m};graphs={name:n.graph(m)for name,m in original.items()};slots={(o.name,i):slot.material for o in parts for i,slot in enumerate(o.material_slots)}
 black={name:team_depth_copy(m,True)for name,m in original.items()};yellow={};edits=[]
 is_gold=v['key'].split('/')[-1]in gold_keys
 if is_gold:
  for name,m in original.items():
   if any(x in name.lower()for x in ['paint','pattern']) and 'Team_Paint' not in name:
    fixed=yellow_white_paint(m);yellow[name]=team_depth_copy(fixed);edits.append({'source':name,'controls':fixed['R114_yellow_exception_controls']})
   else:yellow[name]=team_depth_copy(m)
  assert edits,('Gold artwork must have an explicit 3D material route',v['key'])
 coordinates=np.vstack([n.gk.world_mesh(o)[0]for o in parts]);center=((coordinates.min(0)+coordinates.max(0))/2).tolist()
 rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2;s.cycles.use_denoising=False;s.cycles.seed=0;s.render.dither_intensity=0;s.render.use_motion_blur=False
 prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
 for d in prefs.devices:d.use=d==gpu[0]
 s.cycles.device='GPU';cam=n.gk.ensure_camera('R114 native conditional shield paint');n.gk.aim_camera(cam,center,(0,1,-.025),1.35)
 for color,materials in ([('Yellow',yellow)]if is_gold else[]):
  views=[];masks={name:mask_copy(m)[0]for name,m in materials.items()}
  for label,bank in [('beauty',materials),('mask',masks)]:
   rs.set_view(s,'Standard'if label=='beauty'else'Raw','None')
   for o in parts:
    for i,slot in enumerate(o.material_slots):slot.link='OBJECT';slot.material=bank[slots[o.name,i].name]
   path=W/'shield_exceptions_C'/color/f'{index:02d}_{label}.png';path.parent.mkdir(parents=True,exist_ok=True);assert not path.exists();n.gk.render_png(cam,path,(320,400));views.append({'kind':label,'path':path.relative_to(R).as_posix(),'sha256':n.sha(path)})
  rows.append({'key':v['key'],'color':color,'views':views,'3D_fixed_art_edits':edits if color=='Yellow'else[]})
 assert all(n.c.mesh_hash(o)==mesh[o.name]for o in parts);assert all(n.graph(m)==graphs[name]for name,m in original.items());assert n.sha(R/v['library'])==v['sha256']
 print('## R114 native shield exceptions',index,v['key'],flush=True)
(H/'shield_exception_receipt_C.json').write_text(json.dumps({'rows':rows,'source_geometry_UVs_textures_libraries_unchanged':True,'method':'Dedicated Yellow native material copies: fixed gold-pigment shader branch to white, original non-gold/team/alpha/UVs untouched. Black B passes retained separately. No manual bitmap mask or sprite repaint.'},indent=2)+'\n',encoding='utf8')
