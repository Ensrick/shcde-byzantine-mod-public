"""Actual receiving pixels, labelled only; exact 3.2s playback and all-time sheets."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out';BG=(225,224,215)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)}
def gif(images,durations,p):
 pal=images[len(images)//2].quantize(colors=128);frames=[i.quantize(palette=pal,dither=Image.Dither.NONE) for i in images]
 frames[0].save(p,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2,optimize=True)
 with Image.open(p) as im:assert sum(im.seek(i) or im.info['duration'] for i in range(im.n_frames))==3200
units={};outputs=[];sources=[]
for unit in ('vanguard','sentinel'):
 manifest=OUT/f'{unit}_loop/render_manifest.json';m=json.loads(manifest.read_bytes());assert m['status']=='complete' and m['frames']==list(range(1,386,8));sources.append(pin(manifest));boards=[];games=[]
 for row in m['records']:
  board=Image.new('RGB',(1440,504),BG);draw=ImageDraw.Draw(board)
  for j,view in enumerate(('front34','back','game')):
   r=row['views'][view];p=manifest.parent/r['image'];assert sha(p)==r['sha256'];im=Image.open(p).convert('RGB');assert im.size==(480,480);board.paste(im,(480*j,24));draw.text((480*j+8,6),f'{unit} | {view} | {row["phase"]}',fill=(20,20,20))
   if view=='game':games.append(im)
  boards.append(board)
 edges=[round(100*(f-1)/120)*10 for f in m['frames']];durations=[b-a for a,b in zip(edges,edges[1:])];assert sum(durations)==3200
 p=OUT/f'{unit}_game.gif';gif(games[:-1],durations,p);outputs.append(pin(p));p=OUT/f'{unit}_3view.gif';gif([b.resize((960,336),Image.Resampling.LANCZOS) for b in boards[:-1]],durations,p);outputs.append(pin(p))
 folder=OUT/f'{unit}_overview';folder.mkdir(exist_ok=True);pages=[]
 for start in range(0,49,9):
  page=Image.new('RGB',(960,396),BG);draw=ImageDraw.Draw(page)
  for j,board in enumerate(boards[start:start+9]):
   x,y=j%3*320,j//3*132;draw.text((x+4,y+3),f'{unit}: f{1+(start+j)*8} / {(start+j)*8/120:.2f}s',fill=(20,20,20));page.paste(board.resize((320,112),Image.Resampling.LANCZOS),(x,y+20))
  p=folder/f'all_frames_{start//9+1:02}.png';page.save(p);pages.append(pin(p))
 units[unit]={'games':games,'overview_pages':pages,'source_scene':m['source_scene'],'source_sha256':m['source_sha256']}
combined=[]
for i in range(48):
 b=Image.new('RGB',(960,504),BG);d=ImageDraw.Draw(b)
 for j,unit in enumerate(('vanguard','sentinel')):b.paste(units[unit]['games'][i],(j*480,24));d.text((j*480+8,6),unit.capitalize(),fill=(20,20,20))
 combined.append(b.resize((800,420),Image.Resampling.LANCZOS))
p=OUT/'receivers_game.gif';gif(combined,durations,p);outputs.append(pin(p))
for r in units.values():del r['games']
(OUT/'receiver_media.json').write_text(json.dumps({'schema':'r48_receiver_native_media/1','render_manifests':sources,'units':units,'outputs':outputs,'frames':48,'fps':15,'duration_s':3.2,'scope':'Whole action in three native viewpoints, four-cardinal static keys separately. All49 sampled times represented including exact recovery endpoint. Labelled native renders, resized compact GIFs and overviews. Equipped receiver appearance author-review pending; no install.'},indent=2)+'\n',encoding='utf-8')
print('RECEIVER_MEDIA_PASS',len(outputs))
