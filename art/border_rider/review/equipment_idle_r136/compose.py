"""Compose true native frames into review sheets and full idle loops."""
import sys,json,hashlib,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/border_rider/review/rear_smooth_r78/_tools'))
import imageio_ffmpeg
BG=(38,37,35);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def tile(path,label,size=360):
 im=Image.open(path).convert('RGBA');im.thumbnail((size,size));c=Image.new('RGB',(size,size+30),BG);c.paste(im,((size-im.width)//2,(size-im.height)//2),im);ImageDraw.Draw(c).text((8,size+8),label,fill=(240,237,227));return c
def frame(mode,id,view,i=1):return O/f'_work/frames/{mode}/{id}/{view}/{i:03d}.png'
def sheet(items,dest,cols=4,size=320):
 c=Image.new('RGB',(cols*size,((len(items)+cols-1)//cols)*(size+30)),BG)
 for i,(p,label) in enumerate(items):c.paste(tile(p,label,size),(size*(i%cols),(size+30)*(i//cols)))
 c.save(O/dest,quality=94)
mode=sys.argv[1]
if mode=='bank':
 rec=json.loads((O/'bank_frames.json').read_text());assert len(rec)==30
 for row in rec.values():
  for p,h in row['frames'].items():assert sha(O/p)==h
 ids=['riding','medium','high','low','bow_riding','relaxed','selected','cheer']
 sheet([(frame('bank',id,'case_side'),id.replace('_',' ')) for id in ids],'equipment_states_r136.jpg')
 ids=['standing_shot']+['standing_aim_'+str(i) for i in range(1,8)]
 sheet([(frame('bank',id,'case_side'),'Standing aim '+str(i)) for i,id in enumerate(ids)],'standing_aims_r136.jpg')
 ids=['moving_aim_'+str(i) for i in range(8)]
 sheet([(frame('bank',id,'case_side'),'Moving aim '+str(i)) for i,id in enumerate(ids)],'moving_aims_r136.jpg')
 sheet([(frame('bank',id,'case_side',i),id.replace('_',' ')+' / phase '+str(i)) for id in ('death','arrow_death') for i in (1,2,3)],'death_equipment_r136.jpg',3,400)
elif mode=='idle':
 rec=json.loads((O/'idle_frames.json').read_text())
 exe=imageio_ffmpeg.get_ffmpeg_exe()
 for id,row in rec.items():
  for p,h in row['frames'].items():assert sha(O/p)==h
  n=len(row['source_phases']);views=('quarter','case_side','game');frames=[]
  for i in range(n):
   c=Image.new('RGB',(1152,414),BG)
   for j,v in enumerate(views):c.paste(tile(frame('idle',id,v,i+1),v.replace('_',' '),384),(384*j,0))
   frames.append(c)
  durations=[67,66,67]*(n//3)+[67,66,67][:n%3]
  frames[0].save(O/(id+'_r136.gif'),save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2)
  dest=O/(id+'_r136.mp4');p=subprocess.Popen([exe,'-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1152x414','-framerate','15','-i','pipe:0','-an','-c:v','libx264','-crf','19','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],stdin=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
  for _ in range(2):
   for f in frames:p.stdin.write(f.tobytes())
  p.stdin.close();p.stdin=None;_,err=p.communicate();assert p.returncode==0,err
  q=subprocess.run([exe,'-v','error','-i',str(dest),'-f','null','-'],capture_output=True,creationflags=0x08000000);assert q.returncode==0,q.stderr
  sheet([(frame('idle',id,v,i+1),v+' / phase '+str(i)) for i in (0,n//4,n//2,3*n//4) for v in views],id+'_phases_r136.jpg',3,320)
 sheet([(frame('idle',id,v),id.replace('_',' ')+' / '+v) for id in rec for v in ('quarter','case_side','game')],'spear_idle_angles_r136.jpg',3,400)
else:raise AssertionError(mode)
(O/'media_receipt.json').write_text(json.dumps(dict(files={p.name:sha(p) for p in O.iterdir() if p.suffix in ('.gif','.mp4','.jpg')},frame_receipts={p.name:sha(p) for p in O.iterdir() if p.name in ('bank_frames.json','idle_frames.json')},preview_fps=15,source_fps=30,complete_mp4_decode_pass=mode=='idle',author_review='pending',installed=False),indent=2)+'\n')
