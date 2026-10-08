import bpy,sys,json
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(H),str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import transition_r132 as t
import gear_kit as gk,render_sprites as rs
VIEWS={'left':((1,-.12,-.05),(.10,-.02,1.58),2.6),'right':((-1,-.12,-.05),(.10,-.02,1.58),2.6),'quarter':((.7,-1,-.18),(.10,-.02,1.58),2.9)}
def main():
 rec=json.loads((t.O/'build_receipt.json').read_text());p=R/rec['candidate'];assert t.sha(p)==rec['candidate_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene
 cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset'])
 prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
 for d in prefs.devices:d.use=d.type=='OPTIX'
 sc.cycles.device='GPU';cam=gk.ensure_camera('R132_Transition_Review');frames={}
 indices=(0,12,24,36,45,55,67,84) if '--keys' in sys.argv else range(85)
 for i in indices:
  sc.frame_set(i+1)
  for view,(direction,target,scale) in VIEWS.items():
   out=t.W/f'frames/{view}/{i+1:03d}.png';out.parent.mkdir(parents=True,exist_ok=True)
   gk.aim_camera(cam,Vector(target),Vector(direction),scale);gk.render_png(cam,out,(512,512));frames[out.relative_to(t.O).as_posix()]=t.sha(out)
  if i%12==0:print('## R132 render',i,flush=True)
 (t.O/('key_frames.json' if '--keys' in sys.argv else 'native_frames.json')).write_text(json.dumps(dict(frames=frames,views=VIEWS,candidate_sha256=rec['candidate_sha256'],fps=30,renderer='Native Cycles8 OPTIX, source production materials and sprite lights.',author_review='pending',installed=False),indent=2)+'\n',newline='\n')
if __name__=='__main__':main()
