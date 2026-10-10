"""Unscaled native review frames, labels only; hashes bind every displayed pixel."""
import argparse,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;ROOT=H.parents[3]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);p.add_argument('--stem',required=True);p.add_argument('--loop',action='store_true');p.add_argument('--video-frames',action='store_true');a=p.parse_args();a.manifest=a.manifest.resolve()
m=json.loads(a.manifest.read_bytes());assert m['status']=='complete';pins=[];boards=[]
views=('front','back','left','right');w=m['size_px'];margin=24
for row in m['records']:
 board=Image.new('RGB',(2*w,2*(w+margin)),(225,224,215));draw=ImageDraw.Draw(board)
 for i,v in enumerate(views):
  r=row['views'][v];path=a.manifest.parent/r['image'];assert sha(path)==r['sha256'];im=Image.open(path).convert('RGB');assert im.size==(w,w)
  x,y=(i%2)*w,(i//2)*(w+margin);draw.text((x+8,y+6),v+' | '+row['phase'].replace('loaded lift','loaded lift'),fill=(20,20,20));board.paste(im,(x,y+margin));pins.append({'frame':row['frame'],'view':v,'path':path.relative_to(ROOT).as_posix(),'sha256':r['sha256']})
 boards.append(board)
out=H/'out'/a.stem;outputs=[]
if a.loop:
 # Last endpoint is an exact duplicate of frame1; retain its native still but
 # omit the duplicate from playback. Quantize GIF timing cumulatively to10ms
 # so the 30fps review plays the actual3.2s rather than truncating every33ms.
 playing=boards[:-1];edges=[round(100*(f-m['frames'][0])/m['fps'])*10 for f in m['frames']];durations=[b-a for a,b in zip(edges,edges[1:])]
 # Shared adaptive palette keeps colors stable without changing geometry.
 compact=[im.resize((640,672),Image.Resampling.LANCZOS) for im in playing];palette=compact[len(compact)//2].quantize(colors=128)
 gif=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in compact]
 file=out.with_suffix('.gif');gif[0].save(file,save_all=True,append_images=gif[1:],duration=durations,loop=0,optimize=True,disposal=2);outputs.append(file)
 if a.video_frames:
  folder=H/'out/video_frames';folder.mkdir(exist_ok=True)
  for i,im in enumerate(playing):im.save(folder/f'{i+1:05}.png')
  jobs=[{'frames':str(folder),'fps':m['fps']/m['default_sample_step'],'size':list(playing[0].size),'output':str(H/'out/motion_4view.mp4')}]
  (H/'out/video_jobs.json').write_text(json.dumps(jobs,indent=2)+'\n',encoding='utf-8')
 if all('game' in r['views'] for r in m['records']):
  game=[Image.open(a.manifest.parent/r['views']['game']['image']).convert('RGB') for r in m['records'][:-1]];pal=game[len(game)//2].quantize(colors=128);seq=[im.quantize(palette=pal,dither=Image.Dither.NONE) for im in game];file=H/'out/game_loop.gif';seq[0].save(file,save_all=True,append_images=seq[1:],duration=durations,loop=0,optimize=True,disposal=2);outputs.append(file)
 for frame in (1,65,129,193,225,257,289,321,385):
  if frame in m['frames']:
   file=H/'out'/f'{a.stem}_f{frame:05}.png';boards[m['frames'].index(frame)].save(file);outputs.append(file)
else:
 for board,row in zip(boards,m['records']):
  file=H/'out'/f'{a.stem}_f{row["frame"]:05}.png';board.save(file);outputs.append(file)
receipt={'source_scene':m['source_scene'],'source_sha256':m['source_sha256'],'render_manifest':a.manifest.relative_to(ROOT).as_posix(),'render_manifest_sha256':sha(a.manifest),'source_pixels':pins,'outputs':{p.relative_to(ROOT).as_posix():{'sha256':sha(p),'bytes':p.stat().st_size} for p in outputs},'scope':'Native480px views composed unscaled in static boards/video frames with labels. Compact4viewGIF resized to640x672; GIF palette quantization and exact3.2s timing. Not pose fitting, independent review or approval.'}
out.with_suffix('.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8');print(json.dumps(receipt['outputs'],indent=2))
