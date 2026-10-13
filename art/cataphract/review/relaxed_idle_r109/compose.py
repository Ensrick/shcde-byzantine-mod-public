from pathlib import Path
import json,sys,hashlib,subprocess,imageio_ffmpeg
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';mode=sys.argv[-1]
rec=json.loads((H/f'{mode}_render_receipt.json').read_text());font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
def picture(path):
    im=Image.open(path).convert('RGBA');bg=Image.new('RGBA',im.size,(44,46,50,255));bg.alpha_composite(im);return bg.convert('RGB')
movie=H/f'{mode}_all_angles.mp4';assert not movie.exists()
frames=[]
for f in rec['native_phases']:
    row=Image.new('RGB',(1440,510),(44,46,50));draw=ImageDraw.Draw(row)
    for i,v in enumerate(['quarter','side','rear']):
        row.paste(picture(W/'renders'/mode/v/f'p{f:03d}.png'),(480*i,30));draw.text((480*i+10,7),f'{mode.replace("_"," ")} / {v} / {f/40:.2f}s',font=font,fill='white')
    frames.append(row)
p=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size','1440x510','-framerate','20','-i','pipe:0','-an','-c:v','libx264','-threads','2','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],stdin=subprocess.PIPE)
for im in frames:p.stdin.write(im.tobytes())
p.stdin.close();assert p.wait()==0
reader=imageio_ffmpeg.read_frames(str(movie),pix_fmt='rgb24');metadata=next(reader);decoded=[Image.frombytes('RGB',(1440,510),b) for b in reader];assert len(decoded)==72 and abs(metadata['duration']-3.6)<.03
audit=W/'audit'/mode;audit.mkdir(parents=True,exist_ok=True);pages=[]
for start in range(0,72,12):
    sheet=Image.new('RGB',(1440,6*255),(44,46,50))
    for i,im in enumerate(decoded[start:start+12]):sheet.paste(im.resize((720,255),Image.Resampling.LANCZOS),((i%2)*720,(i//2)*255))
    path=audit/f'decoded_{start:03d}.jpg';sheet.save(path,quality=95);pages.append(path.relative_to(R).as_posix())
close=Image.new('RGB',(1280,1500),(44,46,50));draw=ImageDraw.Draw(close)
for i,name in enumerate(['front','right','left','back']):
    close.paste(picture(W/'renders'/mode/'close'/f'{name}.png'),((i%2)*640,(i//2)*750+30));draw.text(((i%2)*640+10,(i//2)*750+7),name,font=font,fill='white')
out=H/f'{mode}_closeups.jpg';assert not out.exists();close.save(out,quality=95)
(H/f'{mode}_media_receipt.json').write_text(json.dumps({'candidate_sha256':rec['candidate_sha256'],'native_frames':len(rec['native_views']),'decoded_frames':72,'duration_seconds':metadata['duration'],'audit_pages':pages,'media':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [movie,out]},'visual_review':'PENDING; actual full decoded sheets must be inspected. Composition adds backing/captions only.'},indent=2)+'\n',encoding='utf8')
print('R109 composed and decoded',mode,'72frames / 3.6seconds / three complete native views')
