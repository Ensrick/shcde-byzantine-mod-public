"""Review the delivered atlas pixels, aligned by their exported ground pivots."""
from pathlib import Path
import sys,csv,argparse,functools
import numpy as np
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'review/tools'))
from atlas_gif import font,save_gif
PATTERNS=('plain','chi_rho','flower_border','crescent_star','tetragrammatic_cross','four_discs_cross','scalloped_star')
TEAMS={'red':np.array((220,57,46))/255.,'blue':np.array((70,123,220))/255.}
ap=argparse.ArgumentParser();ap.add_argument('--package',type=Path,default=HERE/'out/package');ap.add_argument('--out',type=Path,default=HERE/'out/review');a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
root=a.package/'units/Hoplite/variants'
@functools.lru_cache(maxsize=8)
def pages(folder,page):
    return Image.open(folder/f'page{page}.png').convert('RGBA'),Image.open(folder/f'page{page}_m.png').convert('RGBA')
@functools.lru_cache(maxsize=100)
def table(folder):return {(int(r['slot']),int(r['alt'])):r for r in csv.DictReader((folder/'frames.tsv').open(encoding='utf-8'),delimiter='\t')}
def tile(appearance,track,slot,team='red',size=(210,240),scale=.9):
    folder=root/appearance/track;r=table(folder)[slot,0];im,m=pages(folder,int(r['page']))
    x,y,w,h=(int(r[k]) for k in ('x','y','w','h'));top=im.height-y-h
    colour=np.array(im.crop((x,top,x+w,top+h)));mask=np.array(m.crop((x,top,x+w,top+h)))
    amt=mask[:,:,0:1]/255.;colour[:,:,:3]=np.rint(colour[:,:,:3]*(1-amt+amt*TEAMS[team])).astype(np.uint8)
    sprite=Image.fromarray(colour).resize((round(w*scale),round(h*scale)),Image.Resampling.NEAREST)
    ground=(size[0]//2,size[1]-round(50*scale/.9));pivot=(float(r['pivot_x'])*w*scale,(1-float(r['pivot_y']))*h*scale)
    dx,dy=round(ground[0]-pivot[0]),round(ground[1]-pivot[1])
    bounds=sprite.getchannel('A').getbbox();assert dx+bounds[0]>=0 and dy+bounds[1]>=0 and dx+bounds[2]<=size[0] and dy+bounds[3]<=size[1],(appearance,track,slot,bounds,dx,dy)
    out=Image.new('RGBA',size,(102,95,84,255));out.alpha_composite(sprite,(dx,dy));return out.convert('RGB')
available=[p for p in PATTERNS if (root/(p+'_black')).exists() and (root/(p+'_clean')).exists()]
if available:
    sheet=Image.new('RGB',(880,65+len(available)*265),(38,40,43));d=ImageDraw.Draw(sheet)
    d.text((12,10),'Hoplite final atlas | native scale | red and blue teams',font=font(20),fill='white')
    for i,p in enumerate(available):
        for col,(beard,team) in enumerate((('clean','red'),('black','red'),('clean','blue'),('black','blue'))):
            x=5+col*220;y=65+i*265
            sheet.paste(tile(p+'_'+beard,'body_pikeman',192,team),(x,y+20))
            d.text((x+5,y),p.replace('_',' ')+' / '+beard,font=font(13),fill='#e8e2d5')
    sheet.save(a.out/'appearances.png')
key='scalloped_star_black';actions=[('Walk','body_pikeman',24),('Alert','body_pikeman_alert',75),('Rest','body_pikeman_rest',171),('Dig / reverse fill','body_pikeman_dig',59),('Run','body_pikeman_run',32),('Climb','body_pikeman_ladder',48),('Melee level','body_pikeman',381),('Melee high','body_pikeman',317),('Melee low','body_pikeman',445),('Back death','body_pikeman',758),('Arrow death','body_pikeman',950),('Forward death','body_pikeman',1142),('Celebrate','body_pikeman',179)]
if (root/key).exists():
    sheet=Image.new('RGB',(1400,65+((len(actions)+3)//4)*295),(38,40,43));d=ImageDraw.Draw(sheet);d.text((12,10),'Finished Hoplite | representative atlas frames | native scale',font=font(20),fill='white')
    for i,(label,track,slot) in enumerate(actions):
        x=5+i%4*350;y=65+i//4*295;sheet.paste(tile(key,track,slot,size=(340,270)),(x,y+20));d.text((x+5,y),label,font=font(15),fill='white')
    sheet.save(a.out/'animations.png')
    for label,track,phases,delays in [('Run / 900 ms','body_pikeman_run',[i*16//18 for i in range(18)],[50]*18),('Climb / approved 2.4 s preview','body_pikeman_ladder',list(range(12)),[200]*12)]:
        frames=[]
        for phase in phases:
            frame=Image.new('RGB',(840,575),(38,40,43));d=ImageDraw.Draw(frame);d.text((12,8),label,font=font(19),fill='white')
            for col,facing in enumerate((0,3)):frame.paste(tile(key,track,phase*8+facing,size=(420,540),scale=1.8),(col*420,30))
            frames.append(frame)
        save_gif(a.out/('run.gif' if track.endswith('run') else 'climb.gif'),frames,delays)
        contact=Image.new('RGB',(840*4,575*2),(38,40,43))
        for i in range(8):contact.paste(frames[i*len(frames)//8],(i%4*840,i//4*575))
        contact.save(a.out/('run_contact.png' if track.endswith('run') else 'climb_contact.png'))
print('Review files:',*[str(p) for p in a.out.iterdir()],sep='\n')
