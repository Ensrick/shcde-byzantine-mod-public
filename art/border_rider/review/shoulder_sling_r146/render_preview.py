"""Original Cycles sprite lighting, complete native timing, three review angles."""
import sys,json,os,time
from pathlib import Path
import bpy
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/hoplite/sprites'),str(R/'art/tools')]
import inspect_fitting as read,render_sprites as rs,gear_kit as gk
VIEWS={'front':(0,1,-.18),'right_side':(1,0,-.18),'rear_quarter':(1,-1,-.24)}

def main():
 bank=json.loads((O/'fitting_manifest.json').read_bytes());cfg=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_bytes())['config']
 game=os.environ.get('R146_GAME_ANGLE')=='1'
 views={'game_three_quarter':(.612372436,.612372436,-.5)} if game else VIEWS
 proof=os.environ.get('R146_PROOF')=='1';report={'schema':'r146-native-review/1','views':views,'lighting':cfg['lighting']['preset'],'samples':16,'resolution':[560,760],'target':[0,-.20,2.0],'ortho_scale':5.3,'fps':30,'preview_fps':15,'proof_only':proof,'actions':[]};began=time.time()
 for row in bank['sources']:
  if row['id'] not in ('standing_aim_0','moving_aim_4'):continue
  src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene
  rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
  for d in prefs.devices:d.use=d.type=='OPTIX'
  assert any(d.type=='OPTIX' for d in prefs.devices);sc.cycles.device='GPU';sc.render.threads_mode='FIXED';sc.render.threads=2
  active=set()
  for f in range(691,812,5):
   read.frame(f);active.update(o for o in sc.objects if o.type in ('MESH','CURVE') and not o.hide_render and o.visible_camera)
  for o in sc.objects:
   if o.type in ('MESH','CURVE') and o not in active:o.visible_camera=False
  assert bpy.data.objects['R146_Shoulder_Lance'] in active
  assert sum('Kenchoo_Body' in o.name for o in active)==1
  assert sum('Warrior_Part_Upper' in o.name for o in active)==1
  cam=gk.ensure_camera('R146_Shoulder_Sling_Review');frames=[]
  for view,direction in views.items():
   gk.aim_camera(cam,Vector(report['target']),Vector(direction),report['ortho_scale'])
   for f in ([691,751] if proof else range(691,812,2)):
    read.frame(f);path=O/f'_work/frames_{bank.get("trial","R146")}/{row["id"]}/{view}/{f}.png';path.parent.mkdir(parents=True,exist_ok=True)
    stamp=path.parent/'source.json';bound={'candidate_sha256':row['candidate_sha256'],'view':direction,'target':report['target'],'scale':report['ortho_scale'],'resolution':report['resolution'],'samples':16,'lighting':report['lighting']}
    if stamp.exists():assert json.loads(stamp.read_bytes())==json.loads(json.dumps(bound))
    else:assert not any(path.parent.glob('*.png'));stamp.write_text(json.dumps(bound,indent=2)+'\n',encoding='utf-8')
    if not path.exists():gk.render_png(cam,path,tuple(report['resolution']))
    frames.append({'view':view,'frame':f,'time_s':(f-691)/30,'file':path.relative_to(O).as_posix(),'sha256':read.sha(path)})
   print('## R146 NATIVE RENDER',row['id'],view,len(frames),round(time.time()-began,1),'s',flush=True)
  report['actions'].append({'id':row['id'],'candidate':row['candidate'],'candidate_sha256':row['candidate_sha256'],'frames':frames})
  assert read.sha(src)==row['candidate_sha256']
  report_file='game_render_manifest.json' if game else ('proof_render_manifest.json' if proof else 'render_manifest.json')
  (O/report_file).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
