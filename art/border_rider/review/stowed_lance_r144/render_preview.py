"""Complete native mounted shooting reviews, unchanged original shaders and poses.

Source visibility clocks remain active. Never save temporary rendering state.
"""
import sys,json,time
from pathlib import Path
import bpy
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(O),str(R/'art/hoplite/sprites'),str(R/'art/tools')]
import inspect_fitting as read
import render_sprites as rs,gear_kit as gk
sha=read.sha
VIEWS={'back_quarter':(1,-1,-.22),'game':(-.6,1,-.67)}
PHASES=list(range(691,812,2))

def main():
 bank=json.loads((O/'fitting_manifest.json').read_bytes());rows=bank['sources']
 config=R/'art/border_rider/game_ready_r138/inputs.json';cfg=json.loads(config.read_bytes())['config'];began=time.time()
 report={'schema':'r144-native-complete-mounted-shot-review/1','config':config.relative_to(R).as_posix(),'config_sha256':sha(config),'views':VIEWS,'target':[0,0,1.75],'ortho_scale':5.5,'resolution':[560,660],'lighting':cfg['lighting']['preset'],'samples':24,'source_fps':30,'preview_fps':15,'actions':[],'installed':False}
 for row in rows:
  p=R/row['candidate'];assert sha(p)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene
  rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset'])
  prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();assert any(d.type=='OPTIX' for d in prefs.devices)
  for d in prefs.devices:d.use=d.type=='OPTIX'
  sc.cycles.device='GPU';sc.render.threads_mode='FIXED';sc.render.threads=2
  active=set()
  for f in PHASES:
   read.frame(f);active.update(o for o in sc.objects if o.type in ('MESH','CURVE') and not o.hide_render and o.visible_camera)
  assert bpy.data.objects['R144_Stowed_Lance'] in active
  assert not any(o.name.endswith(('BR_Spear','BR_Spear_Strap')) for o in active)
  for o in sc.objects:
   if o.type in ('MESH','CURVE') and o not in active:o.visible_camera=False
  assert sum('Kenchoo_Body' in o.name for o in active)==1,'Duplicate horse'
  assert sum('Warrior_Part_Upper' in o.name for o in active)==1,'Duplicate rider'
  folder=O/f'_work/frames/{row["id"]}';folder.mkdir(parents=True,exist_ok=True);marker=folder/'source.json'
  stamp={'candidate_sha256':row['candidate_sha256'],'views':VIEWS,'target':report['target'],'scale':report['ortho_scale'],'resolution':report['resolution'],'lighting':report['lighting'],'samples':report['samples']}
  if marker.exists():assert json.loads(marker.read_bytes())==json.loads(json.dumps(stamp)),'Stale native preview cache'
  else:
   assert not any(folder.rglob('*.png')),'Unbound prior native frames'
   marker.write_text(json.dumps(stamp,indent=2)+'\n',encoding='utf-8',newline='\n')
  cam=gk.ensure_camera('R144_Native_Carry_Review');frames=[]
  complete=row['id'] in ('standing_aim_0','standing_aim_4','moving_aim_0','moving_aim_4')
  times=PHASES if complete else [721,751]
  for view,direction in VIEWS.items():
   gk.aim_camera(cam,Vector(report['target']),Vector(direction),report['ortho_scale'])
   for f in times:
    read.frame(f);dest=O/f'_work/frames/{row["id"]}/{view}/{f}.png';dest.parent.mkdir(parents=True,exist_ok=True)
    if not dest.exists():gk.render_png(cam,dest,tuple(report['resolution']))
    frames.append({'view':view,'native_frame':f,'time_s':(f-691)/30,'file':dest.relative_to(O).as_posix(),'sha256':sha(dest)})
   print('## R144 RENDER',row['id'],view,len(times),round(time.time()-began,1),'s',flush=True)
  assert sha(p)==row['candidate_sha256']
  report['actions'].append({'id':row['id'],'candidate':row['candidate'],'candidate_sha256':row['candidate_sha256'],'complete_action':complete,'active_camera_meshes':sorted(o.name for o in active),'frames':frames})
  (O/'render_manifest.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
 # Front/rear close details from the same native source; no raster refitting.
 row=next(r for r in rows if r['id']=='standing_aim_0');p=R/row['candidate'];bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene
 rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset']);sc.cycles.device='GPU';sc.render.threads_mode='FIXED';sc.render.threads=2
 read.frame(691);active={o for o in sc.objects if o.type in ('MESH','CURVE') and not o.hide_render and o.visible_camera}
 for o in sc.objects:
  if o.type in ('MESH','CURVE') and o not in active:o.visible_camera=False
 cam=gk.ensure_camera('R144_Fitting_Details');details=[]
 for view,direction in {'front':(0,1,-.15),'right_rear':(1,-1,-.15),'right_side':(1,0,-.15)}.items():
  gk.aim_camera(cam,Vector((-.25,.0,1.65)),Vector(direction),3.2);dest=O/f'_work/details/{view}.png';dest.parent.mkdir(parents=True,exist_ok=True);gk.render_png(cam,dest,(700,820));details.append({'view':view,'file':dest.relative_to(O).as_posix(),'sha256':sha(dest)})
 report['details']=details;assert sha(p)==row['candidate_sha256']
 (O/'render_manifest.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')

if __name__=='__main__':main()
