"""R116: six-angle review video of a cape loop (system Python).

Verifies every frame in <folder>/views_receipt.json, tiles the six views 3 x 2
with labels, and writes <folder>/<name>_six_views.mp4 (the loop played three
times at 30 fps) plus a still sheet. No pixels are repainted.
  py -3 compose_views_r116.py <folder> <name>
"""
import json,hashlib,subprocess,sys
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import compose_shoot_shield_close_r61 as media
sys.path.insert(0,str(HERE.parents[1]/'review/rear_smooth_r78/_tools'))
import imageio_ffmpeg
LABELS={'front':'front','front_right':'front-right','right_weapon_side':'right (lance side)',
        'back':'back','left_shield_side':'left (shield side)','front_left':'front-left'}

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    folder,name=sys.argv[1],sys.argv[2];OUT=HERE.parents[1]/'review'/folder
    r=json.loads((OUT/'views_receipt.json').read_text());root=Path(r['render_root']);N=r['samples']
    for rel,digest in r['frames'].items():assert sha(root/rel)==digest,rel
    size=400;views=list(r['views'])
    def grid(i):
        im=Image.new('RGB',(size*3,(size+36)*2),media.BG)
        for k,view in enumerate(views):
            im.paste(media.panel(root/view/f'{i+1:03d}.png',f'{LABELS[view]} / {i/30:.2f}s',size),((k%3)*size,(k//3)*(size+36)))
        return im
    w,h=size*3,(size+36)*2
    exe=Path(imageio_ffmpeg.get_ffmpeg_exe());video=OUT/f'{name}_six_views.mp4'
    proc=subprocess.Popen([str(exe),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24',
        '-video_size',f'{w}x{h}','-framerate','30','-i','pipe:0','-an','-c:v','libx264','-preset','fast','-crf','20',
        '-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,creationflags=0x08000000)
    for _ in range(3):
        for i in range(N):proc.stdin.write(grid(i).tobytes())
    proc.stdin.close();proc.stdin=None;_,err=proc.communicate();assert proc.returncode==0,err.decode(errors='replace')
    still=OUT/f'{name}_six_views.jpg';grid(N//2).save(still,quality=92)
    (OUT/'views_media_receipt.json').write_text(json.dumps(dict(views_receipt_sha256=sha(OUT/'views_receipt.json'),
        composer_sha256=sha(__file__),media_sha256={video.name:sha(video),still.name:sha(still)},repeat_count=3,
        native_fps=30,bitmap_interpolation=False,review_only=True,installed=False),indent=2))
    print('six-view video',video)

if __name__=='__main__':main()
