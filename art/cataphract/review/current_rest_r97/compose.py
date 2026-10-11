from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import imageio_ffmpeg,subprocess,json,hashlib,sys
H=Path(__file__).resolve().parent;W=H/'_work';mode=sys.argv[-1];rec=json.loads((H/(mode+'_render_receipt.json')).read_text());font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)
def picture(p):
    im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,(44,46,50,255));bg.alpha_composite(im);return bg.convert('RGB')
views=['quarter','side','opposite'];frames=[]
for f in rec['native_phases']:
    row=Image.new('RGB',(1440,510),(44,46,50));draw=ImageDraw.Draw(row)
    for i,v in enumerate(views):
        im=picture(W/'renders_b'/mode/v/f'p{f:03d}.png');row.paste(im,(480*i,30));draw.text((480*i+10,8),mode.replace('_',' ')+' / '+v+f' / {f/40:.3f}s',font=font,fill='white')
    frames.append(row)
movie=H/(mode+'_all_angles.mp4');assert not movie.exists()
p=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size','1440x510','-framerate','20','-i','pipe:0','-an','-c:v','libx264','-threads','2','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],stdin=subprocess.PIPE)
for im,duration in zip(frames,rec['durations_ms']):
    assert duration%50==0
    for i in range(duration//50):p.stdin.write(im.tobytes())
p.stdin.close();assert p.wait()==0
gif=H/(mode+'_all_angles.gif');assert not gif.exists();small=[im.resize((960,340),Image.Resampling.LANCZOS).convert('P',palette=Image.Palette.ADAPTIVE,colors=192) for im in frames];small[0].save(gif,save_all=True,append_images=small[1:],duration=rec['durations_ms'],loop=0,disposal=2,optimize=True)
reader=imageio_ffmpeg.read_frames(str(movie),pix_fmt='rgb24');metadata=next(reader);decoded=[Image.frombytes('RGB',(1440,510),raw) for raw in reader];assert len(decoded)==72
audit=W/'audit_b';audit.mkdir(exist_ok=True);pages=[]
# Every distinct native review frame is visible on these pages, all three angles.
for start in range(0,len(frames),12):
    sheet=Image.new('RGB',(1440,4*255),(44,46,50))
    for i,im in enumerate(frames[start:start+12]):sheet.paste(im.resize((720,255)),((i%2)*720,(i//2)*255))
    # Twelve frames need six rows, preserving their timestamp/view captions.
    if len(frames[start:start+12])>8:
        sheet=Image.new('RGB',(1440,6*255),(44,46,50))
        for i,im in enumerate(frames[start:start+12]):sheet.paste(im.resize((720,255)),((i%2)*720,(i//2)*255))
    out=audit/(mode+f'_{start:03d}.jpg');sheet.save(out,quality=95);pages.append(out.relative_to(H).as_posix())
close=Image.new('RGB',(1280,1500),(44,46,50));draw=ImageDraw.Draw(close)
for i,v in enumerate(['front','rider_right','rider_left','back']):close.paste(picture(W/'renders_b'/mode/'close'/(v+'.png')),((i%2)*640,(i//2)*750+30));draw.text(((i%2)*640+10,(i//2)*750+8),v,font=font,fill='white')
out=H/(mode+'_rider_closeups.jpg');close.save(out,quality=95)
g=Image.open(gif);duration=sum((g.seek(i) or g.info.get('duration',0)) for i in range(g.n_frames));assert duration==3600
receipt={'status':'Encoding/readback complete; visual review still required','scene_sha256':rec['scene_sha256'],'native_distinct_frames':len(frames),'native_views':3,'decoded_movie_frames':len(decoded),'duration_ms':duration,'decoded_gif_frames':g.n_frames,'audit_pages':pages,'media':{q.name:hashlib.sha256(q.read_bytes()).hexdigest() for q in [movie,gif,out]},'processing':'Actual saved-source renders, alpha composite/captions/codec only. Nonuniform native samples held to their original times, no motion color variants.'}
(H/(mode+'_media_receipt.json')).write_text(json.dumps(receipt,indent=2)+'\n');print('Composed/decoded R97',mode,len(frames)*3,'native view frames',duration,'ms')
