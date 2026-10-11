from pathlib import Path
import bpy,sys,json
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c,render_sprites as rs
read=lambda p:json.loads(p.read_text(encoding='utf8'))
rows=[]
for label,rec in [('before',read(H.parent/'current_shield_downward_r104/checks.json')),('after',read(H/'fit_c_receipt.json'))]:
 p=R/rec['candidate'];assert c.sha(p)==rec['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene
 cfg=read(R/'art/hoplite/sprites/sprite_config.json');rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
 prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
 for d in prefs.devices:d.use=d.type=='OPTIX'
 s.cycles.device='GPU';cam=gk.ensure_camera('R105 matched attachment comparison');rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones
 for f in [0,13]:
  s.frame_set(f);bpy.context.view_layer.update();target=rig.matrix_world@((pb['lowerarm_l'].head+pb['hand_l'].head)/2);target.z+=.02
  for name,d in {'quarter':(-.65,1,-.2),'left':(1,0,-.08)}.items():
   gk.aim_camera(cam,target,d,1.4);dest=W/'compare'/f'{label}_{name}_{f:03d}.png';assert not dest.exists();dest.parent.mkdir(parents=True,exist_ok=True);gk.render_png(cam,dest,(720,720));rows.append({'path':dest.relative_to(R).as_posix(),'sha256':c.sha(dest),'frame':f,'view':name,'version':label,'candidate_sha256':rec['candidate_sha256']})
(H/'comparison_render.json').write_text(json.dumps({'files':rows,'cameras_and_phases_matched':True,'actor_unturned':True},indent=2)+'\n');print('## R105 matched native before and after rendered',flush=True)
