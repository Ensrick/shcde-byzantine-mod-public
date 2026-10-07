"""Review GIFs (every frame 0-59 of the 2.0 s loop) and contact sheets from the production renders. Pillow only."""
from pathlib import Path
from PIL import Image,ImageDraw
import json,hashlib,sys
H=Path(__file__).absolute().parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();KEY=sys.argv[1]
r=json.loads((H/f'build_checks_{KEY}.json').read_text());cand=r['candidate_sha256'];out=H/'out'/f'{KEY}_{cand[:8]}'
LABEL={'sword':'Sword walk R2','axe':'Axe walk R2'}[KEY];BG=(40,43,47)
bank=json.loads((H/f'camera_{KEY}_loops.json').read_text());assert all(x['candidate_sha256']==cand for x in bank.values()),'stale camera bank'
def flat(p):
 pic=Image.open(p).convert('RGBA');bg=Image.new('RGBA',pic.size,BG+(255,));bg.alpha_composite(pic);return bg.convert('RGB')
def sheet(paths,target,cols,size,labels=None):
 w,h=size;im=Image.new('RGB',(cols*w,((len(paths)+cols-1)//cols)*h),(35,38,42))
 for i,path in enumerate(paths):
  pic=flat(path) if isinstance(path,Path) else path;pic.thumbnail((w,h-22));x=(i%cols)*w+(w-pic.width)//2;y=(i//cols)*h;im.paste(pic,(x,y+22));ImageDraw.Draw(im).text(((i%cols)*w+5,y+5),labels[i] if labels else Path(path).stem,fill='white')
 im.save(target,quality=93);return target
evidence=[];framing={}
durations=[30,30,40]*20
for n in ['game','close','side','legs_front','legs_side']:
 paths=[out/n/f'{f:03d}.png' for f in range(60)];assert all(p.exists() for p in paths),n
 boxes=[Image.open(p).getchannel('A').getbbox() for p in paths];assert all(boxes);s=Image.open(paths[0]);crop=(max(0,min(b[0] for b in boxes)-20),max(0,min(b[1] for b in boxes)-30),min(s.width,max(b[2] for b in boxes)+20),min(s.height,max(b[3] for b in boxes)+16))
 frames=[];margins=[]
 for f,p in enumerate(paths):
  pic=Image.open(p).convert('RGBA').crop(crop);b=pic.getchannel('A').getbbox();margins.append(min(b[0],b[1],pic.width-b[2],pic.height-b[3]));im=flat_c=Image.new('RGBA',pic.size,BG+(255,));im.alpha_composite(pic);im=im.convert('RGB');ImageDraw.Draw(im).text((6,6),f'{LABEL} {n} {f:02d} {f/30:.2f}s',fill='white');frames.append(im)
 target=H/f'onehand_walk_r2_{KEY}_{n}.gif';frames[0].save(target,save_all=True,append_images=frames[1:],duration=durations,loop=0,optimize=False,disposal=2)
 g=Image.open(target);dec=[];total=0
 for i in range(g.n_frames):g.seek(i);dec.append(g.convert('RGB').copy());total+=g.info.get('duration',0)
 sheet(dec,H/f'onehand_walk_r2_{KEY}_{n}_decoded.jpg',10,(200,230) if n!='close' else (220,240),[f'{i:02d}' for i in range(len(dec))])
 framing[n]=dict(encoded_frames=g.n_frames,total_ms=total,minimum_margin_px=min(margins),crop=list(crop),camera=bank[n]);evidence+= [target,H/f'onehand_walk_r2_{KEY}_{n}_decoded.jpg'];print('PACKAGED',KEY,n,g.n_frames,total,min(margins),flush=True)
st=out/'stills'
if st.exists():
 for f in [0,8,15,23,30,38,45,53]:
  ps=[st/f'{f:03d}_{v}.png' for v in ['front','right','rear','left','quarter','left_front']]
  if all(p.exists() for p in ps):evidence.append(sheet(ps,H/f'onehand_walk_r2_{KEY}_phase_{f:03d}.jpg',6,(300,320)))
(H/f'framing_{KEY}.json').write_text(json.dumps(dict(candidate_sha256=cand,views=framing),indent=1));(H/f'evidence_{KEY}.json').write_text(json.dumps([dict(path=p.name,sha256=sha(p),opened=False) for p in evidence],indent=1))
