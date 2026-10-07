"""R122 native equipment review, production Cycles lights; no pose edits."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
OUT=R/'art/border_rider/review/deep_windup_r123';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
VIEWS={'right_weapon_side':(1,0,-.12),'rear_right':(.65,-1,-.18),'game':(0,.866025403784,-.5)}
def main():
 args=sys.argv[sys.argv.index('--')+1:];name=args[0];full='full' in args;lite='lite' in args
 rec=json.loads((OUT/(name+'_receipt.json')).read_text());p=R/rec['candidate'];assert sha(p)==rec['candidate_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(p));cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
 samples=4 if lite else 12
 rs.setup_render(cfg,samples);rs.setup_lights(cfg,cfg['lighting']['preset'])
 prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
 for d in prefs.devices:d.use=d.type=='OPTIX'
 bpy.context.scene.cycles.device='CPU' if lite else 'GPU';cam=gk.ensure_camera('BR_R122_Case_Review')
 frames={};indices=range(rec['samples']) if full else sorted(set((0,rec['samples']//3,rec['samples']-1)))
 root=OUT/'_work/views_wide'/name
 views={'left_flank':VIEWS['left_flank']} if lite and full else VIEWS
 for i in indices:
  bpy.context.scene.frame_set(rec['start']+i)
  for view,d in views.items():
   path=root/view/f'{i+1:03d}.png';path.parent.mkdir(parents=True,exist_ok=True)
   target=(0,-.45,1.45) if view=='game' else (.1,-.45,1.5)
   scale=4.3 if view=='game' else 4.8
   if rec['one_shot']:target=(.2,-.05,1.1);scale=5.3
   gk.aim_camera(cam,Vector(target),Vector(d),scale);gk.render_png(cam,path,((384,384) if lite and full else (640,640)))
   frames[path.relative_to(OUT).as_posix()]=sha(path)
  if i%15==0:print('## R122 rendered',name,i,flush=True)
 (OUT/(name+'_views.json')).write_text(json.dumps(dict(candidate_sha256=rec['candidate_sha256'],samples=rec['samples'],frames=frames,views=views,side_target=[.1,-.45,1.5],side_scale=4.8,game_scale=4.3,render_root=root.relative_to(OUT).as_posix(),source_unchanged=sha(p)==rec['candidate_sha256'],renderer=f'Cycles{samples} atlas config lights, '+('CPU' if lite else 'OPTIX')+'; native images, no repaint'),indent=2))
if __name__=='__main__':main()
