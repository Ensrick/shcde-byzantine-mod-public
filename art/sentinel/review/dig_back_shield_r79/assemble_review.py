"""Native pixels only, complete loop at exact source pace, plus all-time sheets."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out';BG=(225,224,215)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)}
def gif(images,durations,p):
 pal=images[len(images)//2].quantize(colors=128)
 frames=[i.quantize(palette=pal,dither=Image.Dither.NONE) for i in images]
 frames[0].save(p,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2,optimize=True)
 with Image.open(p) as im:
  assert im.n_frames==96
  assert sum(im.seek(i) or im.info['duration'] for i in range(im.n_frames))==3200
manifest=OUT/'loop/render_manifest.json';m=json.loads(manifest.read_bytes())
assert m['status']=='complete' and m['frames']==list(range(1,386,4)) and m['views']==['right','back','game']
boards=[];games=[]
for row in m['records']:
 board=Image.new('RGB',(1440,504),BG);draw=ImageDraw.Draw(board)
 for j,view in enumerate(m['views']):
  r=row['views'][view];p=manifest.parent/r['image'];assert sha(p)==r['sha256']
  im=Image.open(p).convert('RGB');assert im.size==(480,480)
  board.paste(im,(480*j,24));draw.text((480*j+8,6),f'Sentinel | {view} | {row["phase"]}',fill=(20,20,20))
  if view=='game':games.append(im)
 boards.append(board)
edges=[round(100*(f-1)/120)*10 for f in m['frames']];durations=[b-a for a,b in zip(edges,edges[1:])];assert sum(durations)==3200
outputs=[]
p=OUT/'sentinel_dig_back_shield_r79.gif';gif([b.resize((960,336),Image.Resampling.LANCZOS) for b in boards[:-1]],durations,p);outputs.append(pin(p))
p=OUT/'sentinel_dig_game_r79.gif';gif(games[:-1],durations,p);outputs.append(pin(p))
folder=OUT/'all_time_sheets';folder.mkdir(exist_ok=True);pages=[]
for start in range(0,97,8):
 page=Image.new('RGB',(1440,1088),BG);draw=ImageDraw.Draw(page)
 for j,board in enumerate(boards[start:start+8]):
  x,y=j%2*720,j//2*272;draw.text((x+4,y+3),f'Frame {1+(start+j)*4} / {(start+j)*4/120:.3f}s',fill=(20,20,20))
  page.paste(board.resize((720,252),Image.Resampling.LANCZOS),(x,y+20))
 p=folder/f'all_times_{start//8+1:02}.png';page.save(p);pages.append(pin(p))
(OUT/'review_media.json').write_text(json.dumps({'schema':'sentinel_dig_back_shield_review/1','render_manifest':pin(manifest),'source_scene':m['source_scene'],'source_sha256':m['source_sha256'],'outputs':outputs,'overview_pages':pages,'sampled_times':97,'gif_frames':96,'gif_duration_s':3.2,'nominal_fps':30,'native_view_count':3,'author_approved':False,'installed':False},indent=2)+'\n')
print('R79_MEDIA_PASS',len(outputs),len(pages))
