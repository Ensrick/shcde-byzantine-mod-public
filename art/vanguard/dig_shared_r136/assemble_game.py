"""Complete game-camera review from the same frozen fitted scene."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;R=H.parents[2];O=H/'out';src=O/'game';m=json.loads((src/'render_manifest.json').read_text());assert m['status']=='complete' and m['frames']==list(range(1,386,8))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
images=[]
for q in m['records']:
 p=src/q['views']['game']['image'];assert sha(p)==q['views']['game']['sha256'];im=Image.open(p).convert('RGB');images.append(im)
edges=[round(100*(f-1)/120)*10 for f in m['frames']];durations=[b-a for a,b in zip(edges,edges[1:])];palette=images[24].quantize(colors=192);frames=[i.quantize(palette=palette,dither=Image.Dither.NONE) for i in images[:-1]]
gif=O/'vanguard_dig_r136_game.gif';frames[0].save(gif,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2,optimize=True)
with Image.open(gif) as im:assert sum(im.seek(i) or im.info['duration'] for i in range(im.n_frames))==3200
folder=O/'game_overview';folder.mkdir(exist_ok=True);pages=[]
for start in range(0,49,9):
 b=Image.new('RGB',(840,918),(218,217,207));d=ImageDraw.Draw(b)
 for j,im in enumerate(images[start:start+9]):
  x,y=j%3*280,j//3*306;b.paste(im.resize((280,280),Image.Resampling.LANCZOS),(x,y+26));d.text((x+8,y+5),f'Game | f{1+(start+j)*8} | {(start+j)*8/120:.2f}s',fill=(20,20,20))
 p=folder/f'all_frames_{start//9+1:02}.png';b.save(p);pages.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p)})
record={'native_manifest':{'path':(src/'render_manifest.json').relative_to(R).as_posix(),'sha256':sha(src/'render_manifest.json')},'gif':{'path':gif.relative_to(R).as_posix(),'sha256':sha(gif)},'pages':pages,'sampled_times':49,'duration_s':3.2,'review_status':'pending actual page inspection','installed':False}
(O/'game_media.json').write_text(json.dumps(record,indent=2)+'\n');print('GAME_MEDIA',len(pages),'pages')
