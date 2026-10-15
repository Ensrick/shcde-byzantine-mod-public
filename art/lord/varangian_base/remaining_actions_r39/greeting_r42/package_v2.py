"""Package actual rendered R42 source times into a compact multi-angle MP4."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw

OWN=Path(__file__).resolve().parent
sys.path.insert(0,str(OWN.parent/'media'))
from common import FF,PROBE,EXPECTED_BINARIES
from pixel_guard import uint8_rgb
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(cmd):
 r=subprocess.run([str(x) for x in cmd],capture_output=True,timeout=180)
 assert r.returncode==0,r.stderr.decode(errors='replace')
 return r.stdout
def main():
 p=argparse.ArgumentParser();p.add_argument('--render',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--fps',type=int,default=30);p.add_argument('--source-step',type=int,default=2);a=p.parse_args()
 r=json.loads(a.render.read_text(encoding='utf-8'));rows=r['records'];views=list(dict.fromkeys(x['view'] for x in rows));assert len(views)==3
 for tool in (FF,PROBE):assert sha(tool)==EXPECTED_BINARIES[str(tool)]
 banks={v:sorted((x for x in rows if x['view']==v),key=lambda x:x['index']) for v in views}
 frames=[x['frame'] for x in banks[views[0]]];assert all([x['frame'] for x in banks[v]]==frames for v in views)
 assert frames==list(range(0,433,a.source_step)) and a.fps*a.source_step==60
 assert all(Path(x['file']).is_file() and sha(x['file'])==x['sha256'] for x in rows)
 a.out.mkdir(parents=True,exist_ok=False);width,height=1440,616
 video=a.out/'Lord_Unarmed_Greeting_Three_Angles.mp4'
 command=[FF,'-hide_banner','-loglevel','error','-nostdin','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{height}','-r',str(a.fps),'-i','pipe:0',
  '-an','-filter_threads','1','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709','-c:v','libx264','-threads','2',
  '-preset','medium','-crf','18','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709',
  '-color_trc','bt709','-movflags','+faststart',video]
 encoder=subprocess.Popen([str(x) for x in command],stdin=subprocess.PIPE,stderr=subprocess.PIPE)
 def compose(index):
  image=Image.new('RGB',(width,height),(38,38,38));draw=ImageDraw.Draw(image)
  for j,v in enumerate(views):
   with Image.open(banks[v][index]['file']) as source:image.paste(source.convert('RGB'),(480*j,40))
   draw.text((480*j+12,10),v.replace('_',' ').title()+f' | {frames[index]/60:.2f}s',fill='white')
  return image
 try:
  for i in range(len(frames)):
   image=compose(i);encoder.stdin.write(image.tobytes());image.close()
  encoder.stdin.close();error=encoder.stderr.read();assert encoder.wait(timeout=180)==0,error.decode(errors='replace')
 finally:
  if encoder.poll() is None:encoder.kill();encoder.wait(timeout=10)
  encoder.stderr.close()
 probe=json.loads(run([PROBE,'-v','error','-select_streams','v:0','-count_frames','-show_streams','-show_format','-of','json',video]))
 st=probe['streams'][0];assert (st['width'],st['height'],st['pix_fmt'],int(st['nb_read_frames']))==(width,height,'yuv420p',len(frames))
 assert st['r_frame_rate']==st['avg_frame_rate']==f'{a.fps}/1' and abs(float(probe['format']['duration'])-len(frames)/a.fps)<.002
 decoder=subprocess.Popen([str(x) for x in [FF,'-hide_banner','-loglevel','error','-nostdin','-threads','2','-i',video,
  '-filter_threads','1','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=full','-f','rawvideo','-pix_fmt','rgb24','pipe:1']],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 errors=[];sheets=[];sheet=None
 try:
  for i in range(len(frames)):
   raw=decoder.stdout.read(width*height*3);assert len(raw)==width*height*3
   actual=np.frombuffer(raw,np.uint8).reshape(height,width,3)
   for j in range(3):uint8_rgb(actual[40:,480*j:480*(j+1),:])
   reference=compose(i);expected=np.asarray(reference,np.uint8);errors.append(float(np.abs(actual.astype(np.int16)-expected).mean()));reference.close()
   if i%20==0:sheet=Image.new('RGB',(1440,3*308),(38,38,38))
   if i%20 in (0,4,8,12,16) or i==len(frames)-1:
    strip=Image.fromarray(actual).resize((720,308),Image.Resampling.LANCZOS)
    slot=(i%20)//4;column=slot%2;row=slot//2
    sheet.paste(strip,(column*720,row*308));strip.close()
   if i%20==19 or i==len(frames)-1:
    path=a.out/f'decoded_{i//20:02d}.jpg';sheet.save(path,quality=90);sheets.append(str(path));sheet.close();sheet=None
  assert not decoder.stdout.read(1);error=decoder.stderr.read();assert decoder.wait(timeout=30)==0,error.decode(errors='replace')
 finally:
  if decoder.poll() is None:decoder.kill();decoder.wait(timeout=10)
  decoder.stdout.close();decoder.stderr.close()
 assert max(errors)<5 and np.mean(errors)<3,'Preserve media: excessive decoded transport error'
 record=dict(status='COMPLETE_ACTUAL_THREE_ANGLE_TRANSPORT; VISUAL_AUTHOR_REVIEW_PENDING',render_receipt_sha256=sha(a.render),
  recipe_sha256=sha(__file__),video=dict(path=str(video),sha256=sha(video),bytes=video.stat().st_size),probe=probe,
  source_frames=frames,source_fps=60,output_fps=a.fps,actual_duration=len(frames)/a.fps,views=views,
  every_decoded_frame_pixel_checked=True,source_composite_errors=errors,review_sheets=sheets,
  scope=r['scope'],author_approved=False,installed=False)
 (a.out/'MEDIA.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8');print(json.dumps(record['video']))
if __name__=='__main__':main()
