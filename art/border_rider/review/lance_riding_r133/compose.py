"""Compose complete native gait review; no motion or texture synthesis."""
import json,sys,subprocess,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/border_rider/review/rear_smooth_r78/_tools'))
import imageio_ffmpeg
BG=(38,37,35)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
rec=json.loads((O/'native_frames.json').read_text())
for p,h in rec['frames'].items():assert sha(O/p)==h
def panel(view,i,size=480):
 im=Image.open(O/f'_work/frames/{view}/{i+1:03d}.png').convert('RGBA');im.thumbnail((size,size))
 c=Image.new('RGB',(size,size+30),BG);c.paste(im,((size-im.width)//2,(size-im.height)//2),im)
 ImageDraw.Draw(c).text((8,size+6),f'{view.replace("_"," ")} / {i/30:.2f}s',fill=(240,237,227));return c
frames=[]
for i in range(24):
 c=Image.new('RGB',(960,510),BG)
 for k,v in enumerate(('quarter','game')):c.paste(panel(v,i),(480*k,0))
 frames.append(c)
gif=O/'spear_riding_r133.gif'
frames[0].save(gif,save_all=True,append_images=frames[1:],duration=[33,33,34]*8,loop=0,disposal=2)
exe=imageio_ffmpeg.get_ffmpeg_exe();dest=O/'spear_riding_r133.mp4'
p=subprocess.Popen([exe,'-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','960x510','-framerate','30','-i','pipe:0','-an','-c:v','libx264','-crf','19','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],stdin=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
for _ in range(5):
 for f in frames:p.stdin.write(f.tobytes())
p.stdin.close();p.stdin=None;_,err=p.communicate();assert p.returncode==0,err
decode=subprocess.run([exe,'-v','error','-i',str(dest),'-f','null','-'],capture_output=True,creationflags=0x08000000);assert decode.returncode==0,decode.stderr
angles=Image.new('RGB',(1440,1020),BG)
for k,v in enumerate(('front','quarter','side','back','shield_side','game')):angles.paste(panel(v,0),(480*(k%3),510*(k//3)))
angles.save(O/'riding_angles_r133.jpg',quality=94)
phases=Image.new('RGB',(1920,1020),BG)
for row,v in enumerate(('quarter','game')):
 for j,i in enumerate((0,6,12,18)):phases.paste(panel(v,i),(480*j,510*row))
phases.save(O/'riding_phases_r133.jpg',quality=94)
complete=Image.new('RGB',(1920,1400),BG)
for i in range(24):complete.paste(panel('quarter',i,320),(320*(i%6),350*(i//6)))
complete.save(O/'full_cycle_review_r133.jpg',quality=94)
(O/'media_receipt.json').write_text(json.dumps({'files':{p.name:sha(p) for p in (gif,dest,O/'riding_angles_r133.jpg',O/'riding_phases_r133.jpg')},'native_scene_sha256':rec['scene_sha256'],'cycle_seconds':.8,'video_repeats':5,'video_decode_pass':True,'author_review':'pending','installed':False},indent=2)+'\n')
print('R133 full gallop media encoded and decoded')
