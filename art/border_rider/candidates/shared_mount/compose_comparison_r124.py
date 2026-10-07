"""Compose actual native before/after images, without pose interpolation."""
import json,hashlib,subprocess,sys
from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;R=H.parents[3]
OUT=R/'art/border_rider/review/rear_draw_r124'
sys.path.insert(0,str(R/'art/border_rider/review/rear_smooth_r78/_tools'))
import imageio_ffmpeg
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def frame(i):
    canvas=Image.new('RGB',(1280,670),(38,37,35));draw=ImageDraw.Draw(canvas)
    for k,(label,text) in enumerate((('before','Previous approved medium'),('after','R124 / deeper straight draw'))):
        im=Image.open(OUT/'_work/comparison'/label/f'{i+1:03d}.png').convert('RGBA')
        canvas.paste(im,(k*640,0),im);draw.text((k*640+12,648),text+f' / {i/30:.2f}s',fill=(245,239,226))
    return canvas
def main():
    p=OUT/'comparison_frames.json';rec=json.loads(p.read_text())
    for label in ('before','after'):
        for name,digest in rec[label]['frames'].items():assert sha(OUT/name)==digest
    exe=imageio_ffmpeg.get_ffmpeg_exe();dest=OUT/'rear_draw_r124_before_after.mp4'
    proc=subprocess.Popen([exe,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24',
        '-video_size','1280x670','-framerate','30','-i','pipe:0','-an','-c:v','libx264','-preset','fast',
        '-crf','19','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],
        stdin=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
    for _ in range(3):
        for i in range(60):proc.stdin.write(frame(i).tobytes())
    proc.stdin.close();proc.stdin=None;_,err=proc.communicate();assert proc.returncode==0,err
    decoded=subprocess.run([exe,'-v','error','-i',str(dest),'-f','null','-'],capture_output=True,creationflags=0x08000000)
    assert decoded.returncode==0,decoded.stderr
    media={dest.name:sha(dest)}
    for phase,indices in (('windup',range(0,10,2)),('delivery',range(10,25,3)),('recovery',range(25,60,7))):
        sheet=Image.new('RGB',(1280,670*len(indices)),(38,37,35))
        for row,i in enumerate(indices):sheet.paste(frame(i),(0,row*670))
        dest=OUT/f'rear_draw_r124_{phase}_comparison.jpg';sheet.save(dest,quality=94);media[dest.name]=sha(dest)
    (OUT/'comparison_media.json').write_text(json.dumps(dict(source_receipt_sha256=sha(p),media=media,
        native_fps=30,complete_decode=True,repeats=3,pose_interpolation=False,composer_sha256=sha(__file__)),indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
