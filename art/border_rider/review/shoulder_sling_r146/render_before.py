"""Unchanged shooting source at the exact review cameras and release phase."""
import sys,json
from pathlib import Path
import bpy
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(O),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/hoplite/sprites'),str(R/'art/tools')]
import inspect_fitting as read,render_sprites as rs,gear_kit as gk
from render_preview import VIEWS
def main():
 bank=json.loads((O/'fitting_manifest.json').read_bytes());cfg=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_bytes())['config'];results=[]
 for row in bank['sources']:
  if row['id'] not in ('standing_aim_0','moving_aim_4'):continue
  source=R/row['source'];assert read.sha(source)==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));sc=bpy.context.scene
  rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
  for d in prefs.devices:d.use=d.type=='OPTIX'
  sc.cycles.device='GPU';sc.render.threads_mode='FIXED';sc.render.threads=2
  active=set()
  for f in range(691,812,5):
   read.frame(f);active.update(o for o in sc.objects if o.type in ('MESH','CURVE') and not o.hide_render and o.visible_camera)
  for ob in sc.objects:
   if ob.type in ('MESH','CURVE') and ob not in active:ob.visible_camera=False
  cam=gk.ensure_camera('R146_Unchanged_Source_Review');frames=[]
  for view,direction in VIEWS.items():
   gk.aim_camera(cam,Vector((0,-.20,2.0)),Vector(direction),5.3);read.frame(751)
   path=O/f'_work/before/{row["id"]}/{view}/751.png';path.parent.mkdir(parents=True,exist_ok=True)
   assert not path.exists();gk.render_png(cam,path,(560,760))
   frames.append({'view':view,'frame':751,'file':path.relative_to(O).as_posix(),'sha256':read.sha(path)})
  results.append({'id':row['id'],'source':row['source'],'source_sha256':row['source_sha256'],'frames':frames})
  assert read.sha(source)==row['source_sha256']
 (O/'before_manifest.json').write_text(json.dumps({'schema':'r146-unchanged-native-before/1','actions':results,'same_camera_scale_frame_lighting':True},indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
