"""Only captions, neutral backing and layout of exact hashed native frames."""
from pathlib import Path
import json,hashlib,subprocess,imageio_ffmpeg
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
loop=read(H/'loop_render_receipt.json');proof=read(H/'proof_receipt_B.json')
for rec in [loop,proof]:
    for row in rec.get('native_frames',rec.get('images',[])):assert sha(R/row['path'])==row['sha256']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
def picture(p):
    im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,(44,46,50,255));bg.alpha_composite(im);return bg.convert('RGB')
def movie(name,frames):
    path=H/name;assert not path.exists();width,height=frames[0].size
    proc=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{width}x{height}',
        '-framerate','20','-i','pipe:0','-an','-c:v','libx264','-threads','2','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(path)],stdin=subprocess.PIPE)
    for frame in frames:proc.stdin.write(frame.tobytes())
    proc.stdin.close();assert proc.wait()==0
    reader=imageio_ffmpeg.read_frames(str(path),pix_fmt='rgb24');meta=next(reader);decoded=[Image.frombytes('RGB',(width,height),b) for b in reader]
    assert len(decoded)==72 and abs(meta['duration']-3.6)<.03
    pages=[];folder=W/'audit'/path.stem;folder.mkdir(parents=True,exist_ok=True)
    for start in range(0,72,12):
        sheet=Image.new('RGB',(width,6*(height//2)),(44,46,50))
        for i,frame in enumerate(decoded[start:start+12]):sheet.paste(frame.resize((width//2,height//2),Image.Resampling.LANCZOS),((i%2)*(width//2),(i//2)*(height//2)))
        out=folder/f'decoded_{start:03d}.jpg';sheet.save(out,quality=95);pages.append(out.relative_to(R).as_posix())
    return {'sha256':sha(path),'decoded_frames':72,'duration_seconds':meta['duration'],'audit_pages':pages,'bytes':path.stat().st_size}
body=[];wrists=[]
for f in loop['native_phases']:
    frame=Image.new('RGB',(1440,510),(44,46,50));draw=ImageDraw.Draw(frame)
    for i,view in enumerate(['quarter','side','rear']):
        frame.paste(picture(W/'loop/after'/view/f'p{f:03d}.png'),(i*480,30));draw.text((i*480+10,6),f'Fitted wrist / {view} / {f/40:.2f}s',font=font,fill='white')
    body.append(frame)
    frame=Image.new('RGB',(960,510),(44,46,50));draw=ImageDraw.Draw(frame)
    for i,stage in enumerate(['before','after']):
        frame.paste(picture(W/'loop'/stage/'wrist'/f'p{f:03d}.png'),(i*480,30));draw.text((i*480+10,6),f'{stage.title()} / {f/40:.2f}s',font=font,fill='white')
    wrists.append(frame)
media={'rest_fitted_wrist.mp4':movie('rest_fitted_wrist.mp4',body),'wrist_before_after.mp4':movie('wrist_before_after.mp4',wrists)}
for title,views,size in [('wrist_comparison',['wrist_front','wrist_side','wrist_quarter'],(640,640)),
                         ('arm_comparison',['arm_front','arm_side','arm_quarter','arm_unobstructed'],(640,800))]:
    width,height=size;sheet=Image.new('RGB',(width*2,(height+30)*len(views)),(44,46,50));draw=ImageDraw.Draw(sheet)
    for i,view in enumerate(views):
        for j,stage in enumerate(['before','after']):
            sheet.paste(picture(W/'proof_B'/stage/(view+'.png')),(j*width,i*(height+30)+30))
            draw.text((j*width+10,i*(height+30)+6),f'{stage.title()} / {view.replace("_"," ")}',font=font,fill='white')
    out=H/(title+'.jpg');assert not out.exists();sheet.save(out,quality=95);media[out.name]={'sha256':sha(out),'bytes':out.stat().st_size}
# Single clear proof for the author: front view, before left / fitted right.
out=H/'wrist_before_after.jpg';assert not out.exists()
sheet=Image.new('RGB',(1280,670),(44,46,50));draw=ImageDraw.Draw(sheet)
for i,stage in enumerate(['before','after']):
    sheet.paste(picture(W/'proof_B'/stage/'wrist_front.png'),(i*640,30));draw.text((i*640+10,6),stage.title(),font=font,fill='white')
sheet.save(out,quality=95);media[out.name]={'sha256':sha(out),'bytes':out.stat().st_size}
(H/'media_receipt.json').write_text(json.dumps({'candidate_sha256':loop['candidate_sha256'],'source_sha256':loop['source_sha256'],
    'media':media,'method':'Only neutral backing, captions, layout and decoded inspection sheets; native 3D fitting, no painted repair.',
    'visual_review':'PENDING; all decoded phases and actual proof views must be inspected.'},indent=2)+'\n',encoding='utf8')
print('R111 full native rest and matched wrist playback composed/decoded.')
