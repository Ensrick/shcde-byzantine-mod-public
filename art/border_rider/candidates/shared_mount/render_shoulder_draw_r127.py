"""Complete equipped motion, exact native frame timing and fixed atlas lights."""
import sys,json,hashlib
from pathlib import Path
import bpy
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
OUT=R/'art/border_rider/review/shoulder_draw_r127';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
VIEWS={'side':((1,0,-.06),(-.15,-.38,1.69),2.8),
    'quarter':((1,1,-.12),(-.1,-.3,1.65),3.1),
    'game':((0,.866025403784,-.5),(0,-.38,1.45),4.3)}
def main():
    rec=json.loads((OUT/'shoulder_draw_r127_receipt.json').read_text());p=R/rec['candidate'];assert sha(p)==rec['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(p));cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
    rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU';cam=gk.ensure_camera('R127_Full_Review');frames={}
    root=OUT/'_work/frames'
    for i in range(rec['samples']):
        bpy.context.scene.frame_set(rec['start']+i)
        for view,(d,target,scale) in VIEWS.items():
            path=root/view/f'{i+1:03d}.png';path.parent.mkdir(parents=True,exist_ok=True)
            gk.aim_camera(cam,Vector(target),Vector(d),scale);gk.render_png(cam,path,(640,640))
            frames[path.relative_to(OUT).as_posix()]=sha(path)
        if i%15==0:print('## R127 equipped motion rendered',i,'of',rec['samples'],flush=True)
    (OUT/'native_frames.json').write_text(json.dumps(dict(candidate_sha256=rec['candidate_sha256'],samples=rec['samples'],fps=30,
        frames=frames,views=VIEWS,source_unchanged=sha(p)==rec['candidate_sha256'],
        render='Cycles8 OPTIX native640px with atlas lights; no pose interpolation, repaint or image generation'),indent=2)+'\n',newline='\n')
if __name__=='__main__':main()
