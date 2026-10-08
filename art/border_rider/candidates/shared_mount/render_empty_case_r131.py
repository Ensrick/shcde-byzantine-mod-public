"""Native production-material review of both equipment states, not a transition."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
O=R/'art/border_rider/review/empty_case_r131'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
VIEWS={'flank':((-1,0,-.12),(.10,-.03,1.60),2.8),
       'quarter':((-.65,-1,-.18),(.10,-.03,1.60),2.8),
       'game':((0,.866025403784,-.5),(0,-.3,1.35),4.3)}
def main():
 rec=json.loads((O/'build_receipt.json').read_text())
 spear=json.loads((R/'art/border_rider/CURRENT_ART.json').read_text())['head_target_r130']['actions']['medium']
 rows={'shoot':dict(candidate=rec['candidate'],candidate_sha256=rec['candidate_sha256'],start=691,n=120,duration=4.),
       'spear':dict(candidate=spear['candidate'],candidate_sha256=spear['candidate_sha256'],start=466,n=30,duration=1.)}
 key_only='--keys' in sys.argv;out={}
 for name,row in rows.items():
  p=R/row['candidate'];assert sha(p)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p))
  cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset'])
  prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
  for d in prefs.devices:d.use=d.type=='OPTIX'
  sc=bpy.context.scene;sc.cycles.device='GPU';cam=gk.ensure_camera('R131_Equipment_Review');frames={}
  indices=sorted(set((0,row['n']//4,row['n']//2,3*row['n']//4,row['n']-1))) if key_only else range(row['n'])
  for i in indices:
   f=row['start']+i/30*sc.render.fps;sc.frame_set(int(f),subframe=f-int(f))
   for view,(d,target,scale) in VIEWS.items():
    if not key_only and view=='game' and i not in (0,row['n']//2,row['n']-1):continue
    path=O/f'_work/frames/{name}/{view}/{i+1:03d}.png';path.parent.mkdir(parents=True,exist_ok=True)
    gk.aim_camera(cam,Vector(target),Vector(d),scale);gk.render_png(cam,path,(512,512));frames[path.relative_to(O).as_posix()]=sha(path)
   if i%15==0:print('## R131 native render',name,i,'of',row['n'],flush=True)
  out[name]=dict(**row,frames=frames,fps=30,source_unchanged=sha(p)==row['candidate_sha256'])
 (O/('key_frames.json' if key_only else 'native_frames.json')).write_text(json.dumps(dict(actions=out,views=VIEWS,renderer='Native Cycles8 OPTIX512px, sprite-config lights and existing materials. No image generation, retouch, or motion interpolation.',recipe_sha256=sha(__file__),continuous_transition=False,author_review='pending',installed=False),indent=2)+'\n',newline='\n')
if __name__=='__main__':main()
