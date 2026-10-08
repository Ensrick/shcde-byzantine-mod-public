"""Arrange verified native renders; no generated artwork or motion edits."""
import sys,json,hashlib,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/border_rider/review/rear_smooth_r78/_tools'))
import imageio_ffmpeg
BG=(38,37,35);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
native=json.loads((O/'native_frames.json').read_text());fit=json.loads((O/'fit_receipt.json').read_text())
assert native['candidate_sha256']==fit['candidate_sha256']
for p,h in native['frames'].items():assert sha(O/p)==h
before=R/'art/border_rider/review/lance_length_r134';old=json.loads((before/'native_frames.json').read_text())['riding']
assert old['scene_sha256']==fit['source_sha256']
for view in ('front','shield_side'):
 p=f'_work/frames/riding/{view}/001.png';assert sha(before/p)==old['frames'][p]
def tile(p,label,size=480):
 im=Image.open(p).convert('RGBA');im.thumbnail((size,size));c=Image.new('RGB',(size,size+30),BG);c.paste(im,((size-im.width)//2,(size-im.height)//2),im);ImageDraw.Draw(c).text((10,size+7),label,fill=(240,237,227));return c
def current(view,i=0,size=480):return tile(O/f'_work/frames/{view}/{i+1:03d}.png',view.replace('_',' '),size)
comparison=Image.new('RGB',(960,1020),BG)
for col,(old,new) in enumerate((('front','front'),('shield_side','case_side'))):
 comparison.paste(tile(R/f'art/border_rider/review/lance_length_r134/_work/frames/riding/{old}/001.png','Before / '+new),(480*col,0))
 comparison.paste(tile(O/f'_work/frames/{new}/001.png','After / '+new),(480*col,510))
comparison.save(O/'bow_mount_before_after_r135.jpg',quality=95)
angles=Image.new('RGB',(1440,1020),BG)
for k,v in enumerate(('front','quarter','side','back','case_side','game')):angles.paste(current(v),(480*(k%3),510*(k//3)))
angles.save(O/'bow_mount_angles_r135.jpg',quality=95)
close=Image.new('RGB',(1440,510),BG)
for k,v in enumerate(('front','case_side','quarter')):close.paste(tile(O/f'_work/close/{v}.png','Attachment / '+v),(480*k,0))
close.save(O/'bow_mount_close_r135.jpg',quality=95)
frames=[]
for i in range(24):
 c=Image.new('RGB',(1296,462),BG)
 for j,v in enumerate(('front','quarter','game')):c.paste(current(v,i,432),(432*j,0))
 frames.append(c)
frames[0].save(O/'bow_mount_riding_r135.gif',save_all=True,append_images=frames[1:],duration=[33,33,34]*8,loop=0,disposal=2)
exe=imageio_ffmpeg.get_ffmpeg_exe();dest=O/'bow_mount_riding_r135.mp4'
p=subprocess.Popen([exe,'-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1296x462','-framerate','30','-i','pipe:0','-an','-c:v','libx264','-crf','19','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],stdin=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
for _ in range(4):
 for f in frames:p.stdin.write(f.tobytes())
p.stdin.close();p.stdin=None;_,err=p.communicate();assert p.returncode==0,err
q=subprocess.run([exe,'-v','error','-i',str(dest),'-f','null','-'],capture_output=True,creationflags=0x08000000);assert q.returncode==0,q.stderr
for v in ('front','quarter','game'):
 sheet=Image.new('RGB',(1920,1400),BG)
 for i in range(24):sheet.paste(current(v,i,320),(320*(i%6),350*(i//6)))
 sheet.save(O/f'bow_mount_{v}_full_cycle.jpg',quality=94)
(O/'media_receipt.json').write_text(json.dumps({'candidate_sha256':fit['candidate_sha256'],'files':{p.name:sha(p) for p in O.iterdir() if p.suffix in ('.mp4','.gif','.jpg')},'native_frame_receipt_sha256':sha(O/'native_frames.json'),'complete_mp4_decode_pass':True,'author_review':'pending','installed':False},indent=2)+'\n')
print('Full native previews composed and video decoded')
