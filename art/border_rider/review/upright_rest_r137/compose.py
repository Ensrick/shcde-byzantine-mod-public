"""Compose unedited native-render frames; verify full video decode."""
import sys,json,hashlib,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/border_rider/review/rear_smooth_r78/_tools'))
import imageio_ffmpeg
mode=sys.argv[1];rec=json.loads((O/(mode+'_frames.json')).read_text());BG=(38,37,35)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def tile(p,label,size=384):
 im=Image.open(p).convert('RGBA');im.thumbnail((size,size));c=Image.new('RGB',(size,size+30),BG);c.paste(im,((size-im.width)//2,(size-im.height)//2),im);ImageDraw.Draw(c).text((8,size+8),label,fill=(240,237,227));return c
media=json.loads((O/(mode+"_media_receipt.json")).read_text()) if (O/(mode+"_media_receipt.json")).exists() else {}
if len(sys.argv)>2:rec={k:r for k,r in rec.items() if k in sys.argv[2:]}
for kind,row in rec.items():
 for p,h in row['frames'].items():assert sha(O/p)==h
 n=len(row['source_phases']);fps=row['display_fps'];frames=[];views=('quarter','side','game')
 for i in range(n):
  c=Image.new('RGB',(1152,414),BG)
  for j,v in enumerate(views):c.paste(tile(O/f'_work/frames/{mode}/{kind}/{v}/{i+1:03d}.png',v+' / '+kind),(j*384,0))
  frames.append(c)
 ticks=[round((i+1)*100/fps)-round(i*100/fps) for i in range(n)]
 dest=O/f'{kind}_{mode}_r137.gif';frames[0].save(dest,save_all=True,append_images=frames[1:],duration=[t*10 for t in ticks],loop=0,disposal=2)
 exe=imageio_ffmpeg.get_ffmpeg_exe();video=O/f'{kind}_{mode}_r137.mp4'
 p=subprocess.Popen([exe,'-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1152x414','-framerate',str(fps),'-i','pipe:0','-an','-c:v','libx264','-crf','19','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],stdin=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
 for f in frames:p.stdin.write(f.tobytes())
 p.stdin.close();p.stdin=None;_,err=p.communicate();assert p.returncode==0,err
 q=subprocess.run([exe,'-v','error','-i',str(video),'-f','null','-'],capture_output=True,creationflags=0x08000000);assert q.returncode==0,q.stderr
 indices=sorted(set([0,n//4,n//2,3*n//4,n-1]));sheet=Image.new('RGB',(1152,414*len(indices)),BG)
 for j,i in enumerate(indices):sheet.paste(frames[i],(0,j*414))
 still=O/f'{kind}_{mode}_phases_r137.jpg';sheet.save(still,quality=93)
 media[kind]=dict(files={x.name:sha(x) for x in (dest,video,still)},full_video_decode=True,phases=n,display_fps=fps,source_candidate_sha256=row['candidate_sha256'])
(O/(mode+'_media_receipt.json')).write_text(json.dumps(media,indent=2)+'\n')
