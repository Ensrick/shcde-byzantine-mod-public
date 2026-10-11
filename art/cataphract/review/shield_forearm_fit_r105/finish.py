"""Presentation of actual native renders; no bitmap editing of unit assets."""
from pathlib import Path
import json,hashlib,subprocess,re,os
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
exe=Path(os.environ['LOCALAPPDATA'])/'Programs/Python/Python313/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe';assert exe.is_file()
def native(path,digest):
 p=R/path;assert sha(p)==digest;im=Image.open(p).convert('RGBA');assert im.getchannel('A').getbbox();bg=Image.new('RGBA',im.size,(52,53,55,255));bg.alpha_composite(im);return bg.convert('RGB')
def sheet(items,dest,columns=4,tile=360):
 assert not dest.exists();height=(tile+24)*((len(items)+columns-1)//columns);out=Image.new('RGB',(columns*tile,height),(52,53,55));draw=ImageDraw.Draw(out)
 for i,item in enumerate(items):
  x=(i%columns)*tile;y=(i//columns)*(tile+24);draw.text((x+5,y+5),item.get('label',f"{item.get('view','')} phase {item.get('frame','')}"),fill='white');im=native(item['path'],item['sha256']);im.thumbnail((tile,tile));out.paste(im,(x+(tile-im.width)//2,y+24+(tile-im.height)//2))
 out.save(dest);return {'path':dest.name,'sha256':sha(dest),'native_images':len(items)}
rows={'sheets':[],'clips':[],'gif':[],'native_images_read':0}
for action,file,prefix in [('downward','action_c_render.json','action_c'),('forward','medium_action_render.json','medium_action')]:
 if not (H/file).exists():continue
 rec=read(H/file);by={v:sorted([x for x in rec['files'] if x['view']==v],key=lambda x:x['frame']) for v in ['quarter','side','rear']};assert len(by['quarter'])==100 and all(len(by[v])==26 for v in ['side','rear'])
 for view,items in by.items():
  step=25 if view=='quarter' else 13
  for index in range(0,len(items),step):rows['sheets'].append(sheet(items[index:index+step],H/f'{action}_{view}_phases_{index//step+1}.png',columns=5 if view=='quarter' else 4,tile=320 if view=='quarter' else 360))
 frames=[];movie=W/'movie'/action;movie.mkdir(parents=True,exist_ok=True)
 for item in by['quarter']:
  im=native(item['path'],item['sha256']);dest=movie/f"p{item['frame']:03d}.png";assert not dest.exists();im.save(dest);frames.append(im)
 dest=H/f'{action}_attack.mp4';assert not dest.exists()
 p=subprocess.run([str(exe),'-hide_banner','-nostdin','-n','-framerate','40','-start_number','0','-i',str(movie/'p%03d.png'),'-frames:v','100','-threads','1','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=90);(W/f'{action}_encode.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,p.stderr.decode(errors='replace')
 p=subprocess.run([str(exe),'-hide_banner','-nostdin','-i',str(dest),'-threads','1','-vf','showinfo','-f','null','-'],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=90);(W/f'{action}_decode.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0;text=p.stderr.decode(errors='replace');n=re.findall(r'\[Parsed_showinfo[^\n]*\bn:\s*(\d+).*?pts_time:([\d.]+)',text);assert len(n)==100 and abs(float(n[-1][1])-2.475)<1e-6 and 'Duration: 00:00:02.50' in text
 rows['clips'].append({'path':dest.name,'sha256':sha(dest),'decoded_frames':100,'duration_seconds':2.5,'fps':40})
 gifframes=[]
 for im in frames[::2]:im=im.copy();im.thumbnail((480,480));gifframes.append(im.quantize(colors=128))
 dest=H/f'{action}_attack.gif';assert not dest.exists();gifframes[0].save(dest,save_all=True,append_images=gifframes[1:],duration=50,loop=0,optimize=False);rows['gif'].append({'path':dest.name,'sha256':sha(dest),'frames':50,'presentation_fps':20,'duration_seconds':2.5})
 rows['native_images_read']+=len(rec['files'])
for file,prefix in [('fit_c_render.json','forearm_closeups'),('medium_d_close_render.json','forward_forearm_closeups'),('comparison_render.json','before_after')]:
 if not (H/file).exists():continue
 rec=read(H/file);items=rec['files']
 if prefix=='before_after':
  items=sorted(items,key=lambda x:(x['frame'],x['view'],0 if x['version']=='before' else 1))
  for x in items:x['label']=f"{x['version']} {x['view']} phase {x['frame']}"
 for index in range(0,len(items),4):rows['sheets'].append(sheet(items[index:index+4],H/f'{prefix}_{index//4+1}.png',columns=2,tile=600))
 rows['native_images_read']+=len(items)
(H/'finish_receipt.json').write_text(json.dumps(rows,indent=2)+'\n');print('R105 actual native presentation complete',rows['native_images_read'],'images; native40fps clips decoded')
