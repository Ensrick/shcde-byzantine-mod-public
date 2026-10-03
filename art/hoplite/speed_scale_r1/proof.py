"""Compare expected display sizes from original/candidate PPUs and unchanged pixels."""
from pathlib import Path
import csv,json,sys
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;HOP=HERE.parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(HOP/'review/tools'))
from atlas_gif import tinted,TEAMS,GROUND_BG
before=ROOT/'runtime/preview/out/units/Hoplite'
after=HERE/'out/staged/units/Hoplite'
cases=[('Walk','body_pikeman',34),('Run','body_pikeman_run',66),
       ('Melee','body_pikeman_combat',306),('Ladder: same size','body_pikeman_ladder',50)]
sheet=Image.new('RGB',(960,460),GROUND_BG);draw=ImageDraw.Draw(sheet);records=[]
for row,root in enumerate((before,after)):
    for column,(label,name,slot) in enumerate(cases):
        track=root/'variants/scalloped_star_clean'/name
        r=next(r for r in csv.DictReader((track/'frames.tsv').open(),delimiter='\t') if int(r['slot'])==slot and r['alt']=='0')
        page=int(r['page']);x,y,w,h=(int(r[n]) for n in ('x','y','w','h'))
        with Image.open(track/f'page{page}.png') as a,Image.open(track/f'page{page}_m.png') as b:
            box=(x,a.height-y-h,x+w,a.height-y)
            tile=tinted(a.crop(box),b.crop(box),TEAMS['red'])
        scale=64/float(r['ppu'])
        tile=tile.resize((round(tile.width*scale),round(tile.height*scale)),Image.Resampling.NEAREST)
        x=column*240+120-round(tile.width*float(r['pivot_x']))
        y=row*230+180-round(tile.height*(1-float(r['pivot_y'])))
        assert column*240<=x and row*230+30<=y
        assert x+tile.width<=(column+1)*240 and y+tile.height<=(row+1)*230
        sheet.paste(tile,(x,y));draw.line((column*240+12,row*230+180,(column+1)*240-12,row*230+180),fill=(128,120,105))
        draw.text((column*240+10,row*230+10),f'{label} | {"installed" if row==0 else "candidate"}',fill='white')
        draw.text((column*240+10,row*230+207),f'ppu {float(r["ppu"]):.5f} | source scale {scale:.2%}',fill='white')
        records.append({'row':row,'track':name,'slot':slot,'ppu':float(r['ppu']),'display_scale':scale})
out=HOP/'review/speed_scale_r1_2026-10-03';out.mkdir(exist_ok=True,parents=True)
sheet.save(out/'size_comparison.png')
(out/'proof.json').write_text(json.dumps({'method':'Expected native pixel sizing from exact packed crop/PPU and normalized pivot; Point sampling approximation, not a live screenshot',
    'samples':records,'model_changed':False,'image_pixels_changed':False,'live_game_observed':False},indent=2)+'\n')
print('Size comparison ready: walk/run/melee enlarged, ladder unchanged')
