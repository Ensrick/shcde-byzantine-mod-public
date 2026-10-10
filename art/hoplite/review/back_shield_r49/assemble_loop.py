"""Native close side/rear loop and every-time overview; exact approved timing."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out';M=ROOT/'art/hoplite/actions/dig_equipped_shared_r48/out/r49_shield_loop/render_manifest.json'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads(M.read_bytes());assert m['status']=='complete' and m['frames']==list(range(1,386,8));boards=[];outputs=[]
for row in m['records']:
 b=Image.new('RGB',(1200,628),(225,224,215));d=ImageDraw.Draw(b)
 for j,v in enumerate(('right','back34')):
  r=row['views'][v];p=M.parent/r['image'];assert sha(p)==r['sha256'];im=Image.open(p).convert('RGB');assert im.size==(600,600);b.paste(im,(j*600,28));d.text((j*600+8,7),v+' | '+row['phase'],fill=(20,20,20))
 boards.append(b)
edges=[round(100*(f-1)/120)*10 for f in m['frames']];durations=[b-a for a,b in zip(edges,edges[1:])];assert sum(durations)==3200
small=[b.resize((960,502),Image.Resampling.LANCZOS) for b in boards[:-1]];pal=small[24].quantize(colors=128);frames=[b.quantize(palette=pal,dither=Image.Dither.NONE) for b in small];p=OUT/'hoplite_back_shield_close.gif';frames[0].save(p,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2,optimize=True);outputs.append(p)
with Image.open(p) as im:assert sum(im.seek(i) or im.info['duration'] for i in range(im.n_frames))==3200
folder=OUT/'overview';folder.mkdir(exist_ok=True)
for start in range(0,49,9):
 page=Image.new('RGB',(960,573),(225,224,215));d=ImageDraw.Draw(page)
 for j,b in enumerate(boards[start:start+9]):
  x,y=j%3*320,j//3*191;d.text((x+4,y+3),f'frame {1+(start+j)*8} / {(start+j)*8/120:.2f}s',fill=(20,20,20));page.paste(b.resize((320,167),Image.Resampling.LANCZOS),(x,y+24))
 p=folder/f'all_frames_{start//9+1:02}.png';page.save(p);outputs.append(p)
r={'render_manifest':M.relative_to(ROOT).as_posix(),'render_manifest_sha256':sha(M),'source_sha256':m['source_sha256'],'duration_s':3.2,'frames':48,'fps':15,'outputs':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size} for p in outputs],'scope':'Native side/rear-quarter views in complete49-time close sequence; loop omits duplicate endpoint, overview includes it. Labels only, compactGIF resized/palette quantized; saved model and approved motion unchanged.'}
(OUT/'loop_media.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');print('CLOSE_LOOP_PASS',len(outputs))
