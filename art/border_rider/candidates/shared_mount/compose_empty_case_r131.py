"""Compose captured native case-state frames; no manufactured draw/stow motion."""
import sys,json,subprocess
from pathlib import Path
from PIL import Image
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path.insert(0,str(H))
import compose_shoulder_draw_r127 as media
O=R/'art/border_rider/review/empty_case_r131'
def main():
 rec=json.loads((O/'native_frames.json').read_text());outputs={};exe=media.imageio_ffmpeg.get_ffmpeg_exe()
 for row in rec['actions'].values():
  for path,digest in row['frames'].items():assert media.sha(O/path)==digest
 # Compare complete four-second shooting cycle with four approved one-second
 # attacks, explicitly two equipment states rather than an animated switch.
 dest=O/'bow_in_hand_and_stowed_r131.mp4'
 proc=subprocess.Popen([exe,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1200x630','-framerate','30','-i','pipe:0','-an','-c:v','libx264','-preset','fast','-crf','19','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],stdin=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
 for _ in range(2):
  for i in range(120):
   canvas=Image.new('RGB',(1200,630),media.BG)
   for k,(name,j,label) in enumerate((('shoot',i,'Bow in hand / empty saddle case'),('spear',i%30,'Spear out / bow stowed'))):
    canvas.paste(media.panel(O/f'_work/frames/{name}/flank/{j+1:03d}.png',label),(600*k,0))
   proc.stdin.write(canvas.tobytes())
 proc.stdin.close();proc.stdin=None;_,err=proc.communicate();assert proc.returncode==0,err.decode()
 dec=subprocess.run([exe,'-hide_banner','-i',str(dest),'-f','null','-'],capture_output=True,text=True,creationflags=0x08000000)
 assert dec.returncode==0 and 'frame=240' in dec.stderr.replace(' ','')
 outputs[dest.name]=media.sha(dest)
 for view in ('flank','quarter','game'):
  sheet=Image.new('RGB',(1200,860),media.BG)
  for k,(name,n) in enumerate((('shoot',120),('spear',30))):
   for j,i in enumerate((0,n//2,n-1)):
    sheet.paste(media.panel(O/f'_work/frames/{name}/{view}/{i+1:03d}.png',f'{name} / {i/30:.2f}s',400),(400*j,430*k))
  p=O/f'{view}_equipment_states.jpg';sheet.save(p,quality=95);outputs[p.name]=media.sha(p)
 sheet=Image.new('RGB',(1800,660),media.BG)
 for k,name in enumerate(('shoot','spear')):
  n=rec['actions'][name]['n']
  for j,i in enumerate((0,n//5,2*n//5,3*n//5,4*n//5,n-1)):
   sheet.paste(media.panel(O/f'_work/frames/{name}/quarter/{i+1:03d}.png',f'{name} / {i/30:.2f}s',300),(300*j,330*k))
 p=O/'whole_cycle_quarter.jpg';sheet.save(p,quality=95);outputs[p.name]=media.sha(p)
 (O/'media_receipt.json').write_text(json.dumps(dict(outputs=outputs,native_frames_sha256=media.sha(O/'native_frames.json'),composer_sha256=media.sha(__file__),decoded_video_frames=240,fps=30,duration_seconds=8,continuous_transition=False,author_review='pending',installed=False),indent=2)+'\n',newline='\n')
 print('R131 native equipment-state video encoded and all240frames decoded')
if __name__=='__main__':main()
