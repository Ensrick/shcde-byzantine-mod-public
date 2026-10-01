"""Package actual Blender renders with the existing game team-tint formula."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'review/tools'))
from atlas_gif import tinted,TEAMS,font,save_gif
RAW=HERE.parent/'actions/_work/medieval_guard'
OUT=HERE.parent/'review/medieval_guard_round1_2026-10-01'
OUT.mkdir(exist_ok=True)

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

candidate=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'))
assert sha(Path(candidate['candidate']))==candidate['candidate_sha256']
receipt={'status':'first guard torso fitting; awaiting author review; no installation',
         'candidate_sha256':candidate['candidate_sha256'],'inputs':{},'outputs':{},
         'actual_check_coverage':'Saved extraction, original UVs/material slots, protected object/pose fingerprint, weight normalization, 17 numeric pose samples; static four-angle and four walk/run pose checks plus 16-phase equipped run preview. Not a check of all actions or continuous garment clearance.'}

def load(folder):
    clip=json.loads((RAW/folder/'clip.json').read_text(encoding='utf-8'))
    expected=candidate['source_sha256'] if folder=='before' else candidate['candidate_sha256']
    assert clip['base_sha256'].lower()==expected
    receipt['inputs'][folder]={'clip':clip,'clip_sha256':sha(RAW/folder/'clip.json')}
    return clip

def frame(folder,phase,facing):
    name=f'p{phase:02d}_f{facing}'
    for suffix in ('.png','_raw_m.png'):
        path=RAW/folder/(name+suffix)
        receipt['inputs'][folder].setdefault('frame_sha256',{})[path.name]=sha(path)
    return tinted(Image.open(RAW/folder/(name+'.png')),Image.open(RAW/folder/(name+'_raw_m.png')),TEAMS['red'])

def sheet(tiles,cols,title,filename):
    width,height=tiles[0][1].size
    rows=(len(tiles)+cols-1)//cols
    out=Image.new('RGB',(cols*width,rows*(height+28)+40),(58,60,63))
    draw=ImageDraw.Draw(out);draw.text((10,8),title,font=font(18),fill='white')
    for i,(label,im) in enumerate(tiles):
        x=(i%cols)*width;y=40+(i//cols)*(height+28)
        draw.text((x+8,y+4),label,font=font(16),fill=(245,211,148))
        out.paste(im,(x,y+28))
    out.save(OUT/filename)

load('before');load('fit_preview')
tiles=[]
for folder,facing,label in [('before',3,'Previous torso'),('fit_preview',3,'Guard armor — front'),('fit_preview',7,'Guard armor — back')]:
    im=frame(folder,20,facing).crop((70,30,570,790)).resize((340,517),Image.Resampling.LANCZOS)
    tiles.append((label,im))
sheet(tiles,3,'Hoplite | medieval guard torso — first fitting','comparison.png')
tiles=[]
for facing,label in [(3,'Front'),(2,'Quarter'),(1,'Side'),(7,'Back')]:
    im=frame('fit_preview',20,facing).resize((320,400),Image.Resampling.LANCZOS)
    tiles.append((label,im))
sheet(tiles,4,'Guard torso, shoulders, belt and skirt | original helmet, beard and limbs','turnaround.png')

for folder,motion in [('run_fit','Run'),('walk_fit','Walk')]:
    load(folder);tiles=[]
    for facing,label in [(2,'Quarter'),(7,'Back')]:
        for phase in (0,4,8,12):
            im=frame(folder,phase,facing).resize((300,375),Image.Resampling.LANCZOS)
            tiles.append((f'{motion} {phase:02d} — {label}',im))
    sheet(tiles,4,f'{motion} | sampled garment fitting, shield hidden for inspection',motion.lower()+'_fit.png')

clip=load('run');phases=clip['phases']
images=[frame('run',p,2) for p in phases]
beauty=[Image.open(RAW/'run'/f'p{p:02d}_f2.png').convert('RGBA') for p in phases]
boxes=[im.getbbox() for im in beauty]
box=(min(b[0] for b in boxes)-8,min(b[1] for b in boxes)-8,max(b[2] for b in boxes)+8,max(b[3] for b in boxes)+8)
images=[im.crop(box) for im in images]
frames=[]
for im in images:
    out=Image.new('RGB',(max(430,im.width),im.height+34),(58,60,63))
    out.paste(im,((out.width-im.width)//2,34))
    ImageDraw.Draw(out).text((10,7),'Guard torso | approved run, 900 ms cycle',font=font(16),fill='white')
    frames.append(out)
delays=[round((i+1)*90/len(frames))*10-round(i*90/len(frames))*10 for i in range(len(frames))]
assert sum(delays)==900
save_gif(OUT/'run.gif',frames,delays)
for p in OUT.iterdir():
    if p.suffix in ('.png','.gif'):receipt['outputs'][p.name]={'sha256':sha(p),'bytes':p.stat().st_size}
(OUT/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print('Packaged guard armor review:',OUT)
