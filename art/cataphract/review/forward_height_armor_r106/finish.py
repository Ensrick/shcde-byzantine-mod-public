from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import os,subprocess,json,re,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
font=ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts/segoeui.ttf'),18)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rec=json.loads((H/'action_render_receipt.json').read_text(encoding='utf8'))
assert all(sha(R/x['path'])==x['sha256'] for x in rec['rows'])
def opaque(p):
    im=Image.open(p).convert('RGBA');back=Image.new('RGB',im.size,(45,45,45));back.paste(im,(0,0),im);return back
enc=W/'encode';enc.mkdir(exist_ok=True)
for f in range(100):opaque(W/'action/quarter'/f'p{f:03d}.png').save(enc/f'p{f:03d}.png')
bin=Path(os.environ['LOCALAPPDATA'])/'Programs/Python/Python313/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe';assert bin.is_file()
dest=H/'raised_forward_thrust.mp4';assert not dest.exists()
p=subprocess.run([str(bin),'-hide_banner','-loglevel','error','-framerate','40','-i',str(enc/'p%03d.png'),'-frames:v','100','-c:v','libx264','-pix_fmt','yuv420p','-crf','18',str(dest)],capture_output=True);assert p.returncode==0,p.stderr.decode(errors='replace')
decode=subprocess.run([str(bin),'-hide_banner','-i',str(dest),'-vf','showinfo','-f','null','-'],capture_output=True);assert decode.returncode==0
stderr=decode.stderr.decode(errors='replace');times=re.findall(r'\bn:\s*(\d+).*?pts_time:([\d.]+)',stderr);assert len(times)==100 and times[-1]==('99','2.475'),times[-3:]
gif=[opaque(W/'action/quarter'/f'p{f:03d}.png') for f in range(0,100,2)]
gif[0].save(H/'raised_forward_thrust.gif',save_all=True,append_images=gif[1:],duration=50,loop=0)
sheet_paths=[]
for view in ['quarter','side','rear']:
    frames=list(range(100)) if view=='quarter' else list(range(0,101,4))
    for page,start in enumerate(range(0,len(frames),25),1):
        subset=frames[start:start+25];canvas=Image.new('RGB',(1500,1600),(45,45,45));draw=ImageDraw.Draw(canvas)
        for i,f in enumerate(subset):
            im=opaque(W/'action'/view/f'p{f:03d}.png');im.thumbnail((300,300));x=(i%5)*300;y=(i//5)*320;canvas.paste(im,(x,y+20));draw.text((x+5,y),f'{view} | frame {f}',font=font,fill='white')
        out=H/f'{view}_phases_{page}.jpg';canvas.save(out,quality=92);sheet_paths.append(out.name)
for suffix,labels in [('delivery',['Before','Raised thrust']),('grip_quarter',['Original grip','Same grip — raised chain']),('arm_side',['Before','Raised chain']),('arm_front',['Before','Raised chain'])]:
    ims=[opaque(W/f'{v}_{suffix}.png') for v in ['before','after']];w,h=ims[0].size;canvas=Image.new('RGB',(w*2,h+36),(45,45,45));draw=ImageDraw.Draw(canvas)
    for i,im in enumerate(ims):canvas.paste(im,(w*i,36));draw.text((w*i+15,5),labels[i],font=font,fill='white')
    canvas.save(H/f'{suffix}_comparison.png')
(H/'media_receipt.json').write_text(json.dumps({'native_mp4_frames':100,'fps':40,'duration_seconds':2.5,'decoded_last_pts':times[-1][1],'gif_frames':50,'gif_duration_ms':2500,'sheets':sheet_paths,'method':'Only untouched native renders plus neutral presentation background and labels. No recolor, generated imagery or sprite masking.','mp4_sha256':sha(dest)},indent=2)+'\n',encoding='utf8')
print('Native full-action media composed and decoded:100 frames/40fps,2.5seconds.')
