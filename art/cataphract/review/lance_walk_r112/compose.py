"""Caption/layout exact native renders and decode full-speed playback for inspection."""
from pathlib import Path
import json, hashlib, subprocess, sys, imageio_ffmpeg
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17)
def save_proof(sheet,name,quality):
 dest=H/name
 if dest.exists():
  assert sha(dest)==read(H/'proof_media_receipt.json')[name]['sha256'],'Existing proof changed; preserve it'
 else:sheet.save(dest,quality=quality)
def image(p):
 im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,(44,46,50,255));bg.alpha_composite(im);return bg.convert('RGB')
proof=read(H/'proof_receipt_A.json')
for row in proof['native_frames']:assert sha(R/row['path'])==row['sha256']
sheet=Image.new('RGB',(1680,1420),(44,46,50));d=ImageDraw.Draw(sheet)
for i,view in enumerate(['quarter','front','right','left','rear']):
 x=(i%3)*560;y=(i//3)*710;sheet.paste(image(W/'proof_A'/view/'p000.png'),(x,y+30));d.text((x+8,y+6),view,font=font,fill='white')
save_proof(sheet,'lance_walk_native_views.jpg',94)
sheet=Image.new('RGB',(1240,820),(44,46,50));d=ImageDraw.Draw(sheet)
for i,view in enumerate(['arm','arm_unobstructed']):
 sheet.paste(image(W/'proof_A'/view/'p000.png'),(i*620,30));d.text((i*620+8,6),view.replace('_',' '),font=font,fill='white')
save_proof(sheet,'lance_grip_arm.jpg',95)
media={name:{'sha256':sha(H/name),'bytes':(H/name).stat().st_size} for name in ['lance_walk_native_views.jpg','lance_grip_arm.jpg']}
if len(sys.argv)>1 and sys.argv[-1]=='proof':
 (H/'proof_media_receipt.json').write_text(json.dumps(media,indent=2)+'\n',encoding='utf8');print('R112 native proof layout prepared.');raise SystemExit
loop=read(H/'loop_render_receipt_A.json')
for row in loop['native_frames']:assert sha(R/row['path'])==row['sha256']
def movie(name,views,widths):
 width=sum(widths);height=590;path=H/name;assert not path.exists()
 proc=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{width}x{height}','-framerate','20','-i','pipe:0','-an','-c:v','libx264','-threads','2','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(path)],stdin=subprocess.PIPE)
 for phase in loop['native_phases']:
  frame=Image.new('RGB',(width,height),(44,46,50));d=ImageDraw.Draw(frame);x=0
  for view,view_width in zip(views,widths):
   frame.paste(image(W/'loop_A'/view/f'p{phase:03d}.png'),(x,30));d.text((x+6,6),f'{view} / {phase/40:.2f}s',font=font,fill='white');x+=view_width
  proc.stdin.write(frame.tobytes())
 proc.stdin.close();assert proc.wait()==0
 reader=imageio_ffmpeg.read_frames(str(path),pix_fmt='rgb24');meta=next(reader);frames=[Image.frombytes('RGB',(width,height),b) for b in reader]
 assert len(frames)==64 and abs(meta['duration']-3.2)<.03
 pages=[];folder=W/'audit'/path.stem;folder.mkdir(parents=True,exist_ok=True)
 for start in range(0,64,8):
  sheet=Image.new('RGB',(width,4*(height//2)),(44,46,50))
  for i,frame in enumerate(frames[start:start+8]):sheet.paste(frame.resize((width//2,height//2),Image.Resampling.LANCZOS),((i%2)*(width//2),(i//2)*(height//2)))
  dest=folder/f'decoded_{start:03d}.jpg';sheet.save(dest,quality=94);pages.append(dest.relative_to(R).as_posix())
 return {'sha256':sha(path),'bytes':path.stat().st_size,'decoded_frames':len(frames),'duration_seconds':meta['duration'],'audit_pages':pages}
media['lance_walk.mp4']=movie('lance_walk.mp4',['quarter','right','rear'],[480]*3)
media['lance_walk_wrist.mp4']=movie('lance_walk_wrist.mp4',['right','wrist'],[480,400])
media['lance_walk_game_angle.mp4']=movie('lance_walk_game_angle.mp4',['game'],[480])
(H/'media_receipt.json').write_text(json.dumps({'candidate_sha256':loop['candidate_sha256'],'media':media,'method':'Actual native Cycles images; neutral backing, captions and layout only. Complete20fps/native3.2s movies decoded; all pages require actual agent visual inspection.'},indent=2)+'\n',encoding='utf8')
print('R112 full native walking and wrist movies composed/decoded.')
