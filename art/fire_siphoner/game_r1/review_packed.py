"""Contact proof from the exact packed atlas, with an offline native tint.

No model/sprite changes. Nearest-neighbour enlargement is for viewing only;
the tint uses the existing native palette equation, not painted masks.
"""
import argparse, csv, json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'runtime/preview/tools'))
from preview_hoplite_team_colour import PALETTE

def make(atlas, output):
    m=json.loads((atlas/'manifest.json').read_text())
    rows={(int(r['slot']),r['alt']=='1'):r for r in csv.DictReader((atlas/'frames.tsv').open(),delimiter='\t')}
    pages=[Image.open(atlas/p['name']).convert('RGBA') for p in m['pages']]
    masks=[Image.open(atlas/p['mask']).convert('RGBA') for p in m['pages']]
    directions=('right-back','right','right-front','front','left-front','left','left-back','back')
    items=[(1512+f,f'rest: {directions[f]}',1) for f in range(8)]
    items += [(1256+f,f'alert: {directions[f]}',2) for f in range(8)]
    actions=[(384+18*8+3,'middle aim, phase 19',1),(2856+18*8+3,'low aim, phase 19',1),
             (3112+18*8+3,'high aim, phase 19',1),(128+15*8+3,'diagonal bash',1),
             (2344+15*8+3,'vertical bash',1),(2600+15*8+3,'cheer',2),
             (680+23*8+3,'arrow corpse + blood',1),(872+23*8+3,'melee corpse + blood',1)]
    # Size the proof cells from all selected sprite extents, including ground
    # shadows/dropped equipment, while keeping one common ground pivot.
    extents=[]
    for slot,_,_ in items+actions:
        r=rows[(slot,False)];w,h=int(r['w']),int(r['h'])
        left=-float(r['pivot_x'])*w;top=-(1-float(r['pivot_y']))*h
        extents.append((left,top,left+w,top+h))
    min_x=math.floor(min(r[0] for r in extents)); min_y=math.floor(min(r[1] for r in extents))
    max_x=math.ceil(max(r[2] for r in extents)); max_y=math.ceil(max(r[3] for r in extents))
    tw,th=max_x-min_x+20,max_y-min_y+32; anchor=(10-min_x,10-min_y)
    cell_w,cell_h=tw*2,th*2
    def tile(slot,label,team=1):
        r=rows[(slot,False)]; page=int(r['page'])
        x,y,w,h=[int(r[k]) for k in ('x','y','w','h')]
        top=pages[page].height-y-h; rect=(x,top,x+w,top+h)
        colour=np.asarray(pages[page].crop(rect),dtype=np.float64)
        red=np.asarray(masks[page].crop(rect),dtype=np.float64)[:,:,0:1]/255
        colour[:,:,:3]=np.rint(colour[:,:,:3]*((1-red)+red*np.array(PALETTE[team])))
        sprite=Image.fromarray(colour.astype(np.uint8),'RGBA')
        cell=Image.new('RGBA',(tw,th),(103,95,83,255))
        pos=(round(anchor[0]-float(r['pivot_x'])*w),round(anchor[1]-(1-float(r['pivot_y']))*h))
        assert pos[0]>=0 and pos[1]>=0 and pos[0]+w<=tw and pos[1]+h<=th,(slot,pos,w,h)
        cell.alpha_composite(sprite,pos)
        cell=cell.convert('RGB').resize((cell_w,cell_h),Image.Resampling.NEAREST)
        ImageDraw.Draw(cell).text((8,cell_h-18),label,fill='white')
        return cell
    sheet=Image.new('RGB',(4*cell_w,40+4*cell_h),(44,42,39)); d=ImageDraw.Draw(sheet)
    d.text((10,10),'Exact packed sprites | offline native red/blue tint | 2x nearest pixels | live QA pending',fill='white')
    for i,(slot,label,team) in enumerate(items): sheet.paste(tile(slot,label,team),((i%4)*cell_w,40+(i//4)*cell_h))
    output.mkdir(parents=True,exist_ok=True); sheet.save(output/'packed_direction_proof.png')
    sheet=Image.new('RGB',(4*cell_w,40+2*cell_h),(44,42,39)); d=ImageDraw.Draw(sheet)
    d.text((10,10),'Exact packed action/death samples | no flame graphics | 2x nearest pixels',fill='white')
    for i,(slot,label,team) in enumerate(actions): sheet.paste(tile(slot,label,team),((i%4)*cell_w,40+(i//4)*cell_h))
    sheet.save(output/'packed_action_proof.png')
    print(output)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--atlas',required=True,type=Path)
    p.add_argument('--out',required=True,type=Path);a=p.parse_args();make(a.atlas,a.out)
