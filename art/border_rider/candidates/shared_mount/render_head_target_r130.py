"""Complete 40 fps equipped review with atlas lights and a face close-up."""
import hashlib,json,sys
from pathlib import Path
import bpy
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
O=R/'art/border_rider/review/head_target_r130'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
VIEWS={'side':((1,0,-.06),(-.15,-.38,1.5),3.5),
       'quarter':((1,1,-.12),(-.1,-.3,1.65),3.1),
       'head':((1,1,-.04),(-.03,-.32,2.035),1.10)}

def main():
    rec=json.loads((O/'build_receipt.json').read_text())
    complete='--full' in sys.argv
    output={}
    for name,row in rec['actions'].items():
        p=R/row['candidate'];assert sha(p)==row['candidate_sha256']
        bpy.ops.wm.open_mainfile(filepath=str(p))
        cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
        rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset'])
        prefs=bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type='OPTIX';prefs.get_devices()
        for device in prefs.devices:device.use=device.type=='OPTIX'
        bpy.context.scene.cycles.device='GPU'
        cam=gk.ensure_camera('R130_Gaze_Review');hashes={}
        indices=range(40) if complete else (0,8,16,24,32,39)
        for i in indices:
            f=row['start']+i/40*row['sample_count']
            bpy.context.scene.frame_set(int(f),subframe=f-int(f))
            for view,(d,target,scale) in VIEWS.items():
                dest=O/f'_work/frames/{name}/{view}/{i+1:03d}.png'
                dest.parent.mkdir(parents=True,exist_ok=True)
                gk.aim_camera(cam,Vector(target),Vector(d),scale)
                if complete and dest.exists():
                    prior=json.loads((O/'key_frames.json').read_text())['actions'][name]
                    assert prior['candidate_sha256']==row['candidate_sha256'],'Stale native key preview'
                    assert sha(dest)==prior['frames'][dest.relative_to(O).as_posix()]
                else:gk.render_png(cam,dest,(640,640))
                hashes[dest.relative_to(O).as_posix()]=sha(dest)
            if i%8==0:print('## R130 native target gaze rendered',name,i,'of40',flush=True)
        output[name]=dict(candidate=row['candidate'],candidate_sha256=row['candidate_sha256'],
            fps=40,sample_count=40 if complete else 6,loop_seconds=1.,frames=hashes,
            views=VIEWS,source_unchanged=sha(p)==row['candidate_sha256'])
    (O/('native_frames.json' if complete else 'key_frames.json')).write_text(json.dumps(dict(actions=output,
        recipe_sha256=sha(__file__),render='Native Cycles8 OPTIX640px atlas lighting;40fps full-scene sampling, no image generation or repainting.',
        author_review='pending',installed=False),indent=2)+'\n',newline='\n')

if __name__=='__main__':main()
