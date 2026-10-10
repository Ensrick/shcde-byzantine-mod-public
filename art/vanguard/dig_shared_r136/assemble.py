"""Label actual native previews; full sequence and exact 3.2-second playback."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;R=H.parents[2];O=H/'out';src=O/'complete';m=json.loads((src/'render_manifest.json').read_text());assert m['status']=='complete' and m['frames']==list(range(1,386,8)) and m['native_image_count']==147
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
boards=[]
for row in m['records']:
 b=Image.new('RGB',(1260,444),(218,217,207));d=ImageDraw.Draw(b)
 for j,v in enumerate(('front34','right','back')):
  p=src/row['views'][v]['image'];assert sha(p)==row['views'][v]['sha256'];im=Image.open(p).convert('RGB');assert im.size==(420,420);b.paste(im,(420*j,24));d.text((420*j+8,6),f'{v} | {row["t"]:.2f}s | {row["phase"]}',fill=(20,20,20))
 boards.append(b)
edges=[round(100*(f-1)/120)*10 for f in m['frames']];durations=[b-a for a,b in zip(edges,edges[1:])];assert sum(durations)==3200
images=[b.resize((945,333),Image.Resampling.LANCZOS) for b in boards[:-1]];palette=images[24].quantize(colors=192);frames=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in images]
p=O/'vanguard_dig_r136_3view.gif';frames[0].save(p,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2,optimize=True)
with Image.open(p) as im:assert sum(im.seek(i) or im.info['duration'] for i in range(im.n_frames))==3200
folder=O/'overview';folder.mkdir(exist_ok=True);pages=[]
for start in range(0,49,4):
 page=Image.new('RGB',(960,1356),(218,217,207));draw=ImageDraw.Draw(page)
 for j,board in enumerate(boards[start:start+4]):
  page.paste(board.resize((960,338),Image.Resampling.LANCZOS),(0,j*339))
 p=folder/f'all_frames_{start//4+1:02}.png';page.save(p);pages.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p)})
boards[-1].save(O/'exact_recovery.png')
receipt={'schema':'vanguard_r136_native_review_media/1','native_manifest':{'path':(src/'render_manifest.json').relative_to(R).as_posix(),'sha256':sha(src/'render_manifest.json')},'gif':{'path':(O/'vanguard_dig_r136_3view.gif').relative_to(R).as_posix(),'sha256':sha(O/'vanguard_dig_r136_3view.gif')},'pages':pages,'sampled_times':49,'views':['front34','right','back'],'duration_s':3.2,'body_motion':'approved Hoplite R47 unchanged; fitted receiving rigid back shield only','team':'native red palette, approved R134 material gain retained','review_status':'pending actual complete pixel inspection, then author review','installed':False}
(O/'media.json').write_text(json.dumps(receipt,indent=2)+'\n');print('ASSEMBLED',len(pages),'pages',len(frames),'gif frames')
