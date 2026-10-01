"""Matched fitting proof and full run loops from actual saved-candidate renders."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent
HOPLITE=HERE.parents[1]
sys.path.insert(0,str(HOPLITE/'review/tools'))
from atlas_gif import tinted,TEAMS,font,save_gif
RAW=HOPLITE/'actions/_work/medieval_guard_round2'
OLD=HOPLITE/'actions/_work/medieval_guard'
OUT=HOPLITE/'review/medieval_guard_round2_2026-10-01'
OUT.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'))
assert sha(Path(manifest['candidate']))==manifest['candidate_sha256']
audit=json.loads((HERE/'audit.json').read_text(encoding='utf-8'))
assert audit['candidate_sha256']==manifest['candidate_sha256']
receipt={'status':'Revised armor fit awaiting author review; existing motion approvals preserved; no atlas/install',
         'candidate_sha256':manifest['candidate_sha256'],'audit_sha256':sha(HERE/'audit.json'),
         'inputs':{},'outputs':{},'check_coverage':audit['coverage']}

def load(folder,old=False):
    root=OLD if old else RAW
    clip=json.loads((root/folder/'clip.json').read_text(encoding='utf-8'))
    expected=manifest['source_sha256'] if old or folder=='before-run' else manifest['candidate_sha256']
    assert clip['base_sha256'].lower()==expected
    label='r1_'+folder if old else folder
    receipt['inputs'][label]={'clip_sha256':sha(root/folder/'clip.json'),'base_sha256':clip['base_sha256'],'camera':clip['camera'],
                            'body_close':clip.get('body_close_camera'),'samples':clip['render']['samples'],'phases':clip['phases'],'facings':clip['facings'],'frames':{}}
    return clip
def frame(folder,phase,facing,old=False):
    root=OLD if old else RAW;label='r1_'+folder if old else folder
    key=f'p{phase:02d}_f{facing}'
    for suffix in ('.png','_raw_m.png'):
        p=root/folder/(key+suffix);receipt['inputs'][label]['frames'][p.name]=sha(p)
    return tinted(Image.open(root/folder/(key+'.png')),Image.open(root/folder/(key+'_raw_m.png')),TEAMS['red'])
def sheet(tiles,cols,title,filename):
    w,h=tiles[0][1].size;rows=(len(tiles)+cols-1)//cols
    out=Image.new('RGB',(cols*w,rows*(h+28)+38),(58,60,63));d=ImageDraw.Draw(out)
    d.text((8,7),title,font=font(18),fill='white')
    for i,(label,im) in enumerate(tiles):
        x=(i%cols)*w;y=38+(i//cols)*(h+28)
        d.text((x+8,y+4),label,font=font(15),fill=(245,211,148));out.paste(im,(x,y+28))
    out.save(OUT/filename)

load('fit_preview',True);load('first_fit')
tiles=[]
for folder,facing,label,old in [('fit_preview',3,'Previous fitting',True),('first_fit',3,'Revised — front',False),('first_fit',7,'Revised — back',False)]:
    tiles.append((label,frame(folder,20,facing,old).crop((70,30,570,790)).resize((340,517),Image.Resampling.LANCZOS)))
sheet(tiles,3,'Roomier guard armor | shorter helmet mail | original skirt','comparison.png')
tiles=[(label,frame('first_fit',20,f).resize((320,400),Image.Resampling.LANCZOS)) for f,label in [(3,'Front'),(2,'Quarter'),(1,'Side'),(7,'Back')]]
sheet(tiles,4,'Revised fitting | original motion and equipment preserved','turnaround.png')
tiles=[]
for old in (True,False):
    for f,label in [(3,'Front'),(1,'Side'),(7,'Back')]:
        folder='fit_preview' if old else 'first_fit'
        im=frame(folder,20,f,old).crop((125,65,525,400)).resize((400,335),Image.Resampling.LANCZOS)
        tiles.append((('Before — ' if old else 'After — ')+label,im))
sheet(tiles,3,'Shoulder plate articulation and helmet curtain | matched standing pose','shoulders.png')

close=load('run-close');game=load('run-game');walk=load('walk-fit');load('before-run')
tiles=[]
for folder,label in [('before-run','Before'),('run-close','After')]:
    for phase in (0,4,8,12):
        im=frame(folder,phase,1).resize((300,375),Image.Resampling.LANCZOS)
        tiles.append((f'{label} — run {phase:02d}',im))
sheet(tiles,4,'Cuirass fit in motion | matched side camera and poses','run_side_comparison.png')

def loop(folder,facing,filename,title,maxwidth):
    phases=receipt['inputs'][folder]['phases'];ims=[frame(folder,p,facing) for p in phases]
    if folder=='run-game':
        boxes=[Image.open(RAW/folder/f'p{p:02d}_f{facing}.png').convert('RGBA').getbbox() for p in phases]
        box=(min(b[0] for b in boxes)-8,min(b[1] for b in boxes)-8,max(b[2] for b in boxes)+8,max(b[3] for b in boxes)+8)
        ims=[im.crop(box) for im in ims]
    scale=min(1.,maxwidth/ims[0].width)
    ims=[im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS) for im in ims]
    frames=[]
    for im in ims:
        out=Image.new('RGB',(max(450,im.width),im.height+32),(58,60,63));out.paste(im,((out.width-im.width)//2,32))
        ImageDraw.Draw(out).text((8,6),title,font=font(15),fill='white');frames.append(out)
    delays=[round((i+1)*90/len(frames))*10-round(i*90/len(frames))*10 for i in range(len(frames))]
    assert sum(delays)==900 and len(frames)==16
    size=save_gif(OUT/filename,frames,delays);assert size<5e6
    # Read the actual encoded GIF back, not just the input frames, for contact-sheet inspection.
    encoded=Image.open(OUT/filename);tiles=[]
    for i in range(encoded.n_frames):
        encoded.seek(i);im=encoded.convert('RGB')
        im=im.resize((240,round(im.height*240/im.width)),Image.Resampling.LANCZOS)
        tiles.append((f'Phase {phases[i]:02d}',im))
    sheet(tiles,8,title,Path(filename).stem+'_all_phases.png')
loop('run-close',1,'run_side.gif','Revised cuirass | side view | approved 900 ms run',480)
loop('run-close',2,'run_quarter.gif','Revised shoulders | quarter view | 900 ms run',480)
loop('run-game',2,'run_game.gif','Revised armor | game camera | 900 ms run',480)
tiles=[]
for facing,label in [(1,'Side'),(2,'Quarter'),(7,'Back')]:
    for phase in (0,4,8,12):
        tiles.append((f'{label} — walk {phase:02d}',frame('walk-fit',phase,facing).resize((300,375),Image.Resampling.LANCZOS)))
sheet(tiles,4,'Original walk and skirt | sampled armor fitting','walk_fit.png')
for p in OUT.iterdir():
    if p.suffix in ('.png','.gif'):receipt['outputs'][p.name]={'sha256':sha(p),'bytes':p.stat().st_size}
(OUT/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print('R2 review saved:',OUT)
