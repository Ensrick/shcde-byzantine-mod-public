"""Compose native R122 pixels into review sheets/video; no asset repainting."""
import sys,json,hashlib,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;R=H.parents[3];OUT=R/'art/border_rider/review/rear_draw_r124'
sys.path.insert(0,str(R/'art/border_rider/review/rear_smooth_r78/_tools'))
import imageio_ffmpeg
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
BG=(38,37,35);SIZE=600
LABELS={'rear_draw_r124':'Straight rearward draw R124','jab_r117':'Low thrust','stab_r118':'Downward thrust','medium_r120':'Medium thrust','high_r121':'High thrust','cheer_r112':'Lance salute','death_r114':'Ordinary fall','arrow_death_r115':'Arrow fall'}
def panel(path,label,size=SIZE):
 source=Image.open(path).convert('RGBA');source.thumbnail((size,size),Image.Resampling.LANCZOS)
 p=Image.new('RGB',(size,size+30),BG);p.paste(source,((size-source.width)//2,(size-source.height)//2),source)
 ImageDraw.Draw(p).text((8,size+7),label,fill=(240,237,227));return p
def main():
 media={};sources={}
 for file in sorted(OUT.glob('*_views.json')):
  rec=json.loads(file.read_text());name=file.stem.removesuffix('_views');sources[file.name]=sha(file)
  for rel,digest in rec['frames'].items():assert sha(OUT/rel)==digest,rel
  n=rec['samples'];views=list(rec['views']);root=OUT/rec.get('render_root','_work/views/'+name);available=sorted({int(Path(rel).stem)-1 for rel in rec['frames']})
  def grid(i):
   p=Image.new('RGB',(SIZE*len(views),(SIZE+30)),BG)
   for k,v in enumerate(views):p.paste(panel(root/v/f'{i+1:03d}.png',f'{LABELS[name]} / {v} / {i/30:.2f}s'),(k*SIZE,0))
   return p
  sheet=Image.new('RGB',(SIZE*len(views),(SIZE+30)*len(available if len(available)<10 else (0,n//3,n-1))),BG)
  indices=available if len(available)<10 else (0,n//3,n-1)
  for k,i in enumerate(indices):sheet.paste(grid(i),(0,k*(SIZE+30)))
  p=OUT/f'{name}_angles.jpg';sheet.save(p,quality=94);media[p.name]=sha(p)
  if len(available)==n:
   p=OUT/f'{name}_bow_cased.mp4';exe=imageio_ffmpeg.get_ffmpeg_exe()
   proc=subprocess.Popen([exe,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{SIZE*len(views)}x{SIZE+30}','-framerate','30','-i','pipe:0','-an','-c:v','libx264','-preset','fast','-crf','20','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(p)],stdin=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
   for _ in range(3):
    for i in range(n):proc.stdin.write(grid(i).tobytes())
   proc.stdin.close();proc.stdin=None;_,err=proc.communicate();assert proc.returncode==0,err.decode()
   check=subprocess.run([exe,'-v','error','-i',str(p),'-f','null','-'],capture_output=True,creationflags=0x08000000);assert check.returncode==0,check.stderr
   media[p.name]=sha(p)
   for v in [v for v in ('right_weapon_side','rear_right','game') if v in views]:
    p=OUT/f'{name}_{v}_cycle.jpg';count=len(range(0,n,5));sheet=Image.new('RGB',(300*6,330*((count+5)//6)),BG)
    for k,i in enumerate(range(0,n,5)):
     sheet.paste(panel(root/v/f'{i+1:03d}.png',f'{v} / {i/30:.2f}s',300),((k%6)*300,(k//6)*330))
    sheet.save(p,quality=93);media[p.name]=sha(p)
 (OUT/'media_receipt.json').write_text(json.dumps(dict(sources=sources,media=media,composer_sha256=sha(__file__),native_fps=30,video_complete_decode=True,repeat_count=3,pose_interpolation=False,asset_repainting=False,installed=False),indent=2))
 print('R124 native review composed',len(media),'outputs')
if __name__=='__main__':main()
