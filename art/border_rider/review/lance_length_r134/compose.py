"""Arrange unedited native renders for length review and decode the entire video."""
import sys,json,hashlib,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/border_rider/review/rear_smooth_r78/_tools'))
import imageio_ffmpeg
BG=(38,37,35);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
native=json.loads((O/'native_frames.json').read_text())
for rec in native.values():
 for p,h in rec['frames'].items():assert sha(O/p)==h
def tile(p,label,size=480):
 im=Image.open(p).convert('RGBA');im.thumbnail((size,size))
 c=Image.new('RGB',(size,size+30),BG);c.paste(im,((size-im.width)//2,(size-im.height)//2),im)
 ImageDraw.Draw(c).text((10,size+7),label,fill=(240,237,227));return c
def current(action,view,i=0,size=480):return tile(O/f'_work/frames/{action}/{view}/{i+1:03d}.png',action.replace('_',' ')+' / '+view.replace('_',' '),size)
def clip(action,n,out):
 frames=[]
 for i in range(n):
  c=Image.new('RGB',(960,510),BG)
  for col,v in enumerate(('quarter','game')):c.paste(current(action,v,i),(480*col,0))
  frames.append(c)
 frames[0].save(O/(out+'.gif'),save_all=True,append_images=frames[1:],duration=[33,33,34]*(n//3),loop=0,disposal=2)
 exe=imageio_ffmpeg.get_ffmpeg_exe();p=subprocess.Popen([exe,'-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','960x510','-framerate','30','-i','pipe:0','-an','-c:v','libx264','-crf','19','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(O/(out+'.mp4'))],stdin=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
 for _ in range(4):
  for f in frames:p.stdin.write(f.tobytes())
 p.stdin.close();p.stdin=None;_,err=p.communicate();assert p.returncode==0,err
 q=subprocess.run([exe,'-v','error','-i',str(O/(out+'.mp4')),'-f','null','-'],capture_output=True,creationflags=0x08000000);assert q.returncode==0,q.stderr
 sheet=Image.new('RGB',(1920,350*((n+5)//6)),BG)
 for i in range(n):sheet.paste(current(action,'quarter',i,320),(320*(i%6),350*(i//6)))
 sheet.save(O/(out+'_full_cycle.jpg'),quality=94)
clip('riding',24,'longer_lance_riding_r134')
comparison=Image.new('RGB',(1440,1020),BG)
for col,v in enumerate(('quarter','side','game')):
 comparison.paste(tile(R/f'art/border_rider/review/lance_riding_r133/_work/frames/{v}/001.png','Before / '+v),(480*col,0))
 comparison.paste(tile(O/f'_work/frames/riding/{v}/001.png','After / lance +15% / '+v),(480*col,510))
comparison.save(O/'lance_before_after_r134.jpg',quality=94)
angles=Image.new('RGB',(1440,1020),BG)
for k,v in enumerate(('front','quarter','side','back','shield_side','game')):angles.paste(current('riding',v),(480*(k%3),510*(k//3)))
angles.save(O/'lance_angles_r134.jpg',quality=94)
if 'medium' in native:clip('medium',30,'longer_lance_attack_r134')
others=[k for k in native if k not in ('riding','medium')]
if others:
 sheet=Image.new('RGB',(1440,510*((len(others)+2)//3)),BG)
 for k,action in enumerate(others):sheet.paste(current(action,'quarter',1 if 'death' in action else 0),(480*(k%3),510*(k//3)))
 sheet.save(O/'other_action_length_checks_r134.jpg',quality=94)
(O/'media_receipt.json').write_text(json.dumps({'files':{p.name:sha(p) for p in O.iterdir() if p.suffix in ('.mp4','.gif','.jpg')},'native_frame_receipt_sha256':sha(O/'native_frames.json'),'complete_mp4_decode_pass':True,'motion_edited':False,'author_review':'pending','installed':False},indent=2)+'\n')
print('Full native previews composed and videos decoded')
