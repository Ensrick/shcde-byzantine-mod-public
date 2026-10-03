"""Label and assemble original rendered pixels, without paint or regeneration."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;ROOT=HERE/'review'
FINAL='candidate_final'
if (ROOT/FINAL/'frames.json').exists():
    report=[]
    for path in (ROOT/FINAL).rglob('*.png'):
        img=Image.open(path);bounds=img.getchannel('A').point(lambda v:255 if v>=10 else 0).getbbox()
        if bounds and (bounds[0]<3 or bounds[1]<3 or bounds[2]>img.width-3 or bounds[3]>img.height-3):
            report.append({'path':str(path),'bounds':bounds,'resolution':img.size})
    receipt=json.loads((HERE/'receipt.json').read_text())
    framing={'candidate_sha256':receipt['candidate_sha256'],'sample_count':len(list((ROOT/FINAL).rglob('*.png'))),
             'clipped_or_tight_frames':report,'threshold_alpha':10,'minimum_margin_pixels':3,
             'framing':'Wider side aspect retained from R2; no scale, camera or pixel stretching.',
             'limitations':['Alpha-edge check certifies framing for these sampled render pixels, not an anatomical or animation-quality pass.']}
    (HERE/'framing.json').write_text(json.dumps(framing,indent=2)+'\n')
    assert not report,('Review crops must be fixed',len(report))
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)
views=('front','left','right','rear','quarter')
def panel(path,label):
    raw=Image.open(path).convert('RGBA');bg=Image.new('RGBA',raw.size,(49,51,56,255));bg.alpha_composite(raw)
    out=Image.new('RGB',(raw.width,raw.height+25),(29,31,35));out.paste(bg.convert('RGB'),(0,25));ImageDraw.Draw(out).text((7,4),label,font=font,fill='white');return out
def sheet(mode,variant,vs,indices,name):
    cells=[[panel(ROOT/mode/variant/v/f'{i:03d}.png',f'{v}: {i/20:.2f}s') for i in indices] for v in vs]
    w=max(im.width for row in cells for im in row);h=cells[0][0].height;out=Image.new('RGB',(w*len(indices),h*len(vs)))
    for y,row in enumerate(cells):
        for x,im in enumerate(row):out.paste(im,(x*w+(w-im.width)//2,y*h))
    out.save(ROOT/name)
def gif(mode,variant,vs,name):
    frames=[]
    for i in range(58):
        cells=[panel(ROOT/mode/variant/v/f'{i:03d}.png',v) for v in vs];h=cells[0].height
        out=Image.new('RGB',(sum(im.width for im in cells),h));x=0
        for im in cells:out.paste(im,(x,0));x+=im.width
        frames.append(out)
    frames[0].save(ROOT/name,save_all=True,append_images=frames[1:],duration=50,loop=0,disposal=2)
if (ROOT/'original/middle/quarter/057.png').exists():
    sheet('original','middle',('right','quarter'),(0,6,12,18,24,33,40,47,57),'original_phases.jpg')
if (ROOT/FINAL/'middle/quarter/057.png').exists():
    sheet(FINAL,'middle',views,(0,6,12,18,24,33,40,47,57),'candidate_all_phases.jpg')
    gif(FINAL,'middle',('front','right','quarter'),'middle_front_side_quarter.gif')
    gif(FINAL,'middle',('left','rear'),'middle_left_rear.gif')
for variant in ('low','high','ready'):
    if (ROOT/FINAL/variant/'quarter/057.png').exists():
        gif(FINAL,variant,('right','quarter'),variant+'_cycle.gif')
        sheet(FINAL,variant,('right','quarter'),(0,6,12,18,24,33,40,47,57),variant+'_phases.jpg')
if (ROOT/FINAL/'holds/high_quarter.png').exists():
    out=Image.new('RGB',(3*480,2*465),(29,31,35))
    for y,view in enumerate(('right','quarter')):
        for x,variant in enumerate(('low','middle','high')):
            im=panel(ROOT/FINAL/'holds'/f'{variant}_{view}.png',f'{variant} / {view}');out.paste(im,(x*480+(480-im.width)//2,y*465))
    out.save(ROOT/'aim_angles.jpg')
print('Media assembled from rendered pixels only')

# Source/candidate actual knee skin at identical times and the same camera.
source=HERE.parent/'r2/review/candidate_final/middle/quarter'
out=Image.new('RGB',(245*7,240*2),(35,36,40));d=ImageDraw.Draw(out)
for y,folder in enumerate((source,ROOT/FINAL/'middle/quarter')):
    for x,i in enumerate((0,4,8,12,16,20,24)):
        im=Image.open(folder/f'{i:03d}.png').convert('RGBA');bg=Image.new('RGBA',im.size,(49,51,56,255));bg.alpha_composite(im)
        # Nearest source pixels enlarged for joint inspection, no interpolation smoothing.
        cut=bg.convert('RGB').crop((50,182,230,340)).resize((245,210),Image.Resampling.NEAREST)
        out.paste(cut,(245*x,240*y+30));d.text((245*x+3,240*y+4),f'{"R2 left first" if y==0 else "R3 right first"} {i/20:.2f}s',font=font,fill='white')
out.save(ROOT/'step_before_after.jpg')

ids=(3,6,9,12,15,18,21,24)
out=Image.new('RGB',(220*len(ids),210*len(views)),(45,47,52));d=ImageDraw.Draw(out)
for y,v in enumerate(views):
    for x,i in enumerate(ids):
        path=ROOT/FINAL/'middle'/v/f'{i:03d}.png';im=Image.open(path).convert('RGBA')
        bg=Image.new('RGBA',im.size,(49,51,56,255));bg.alpha_composite(im)
        cut=bg.convert('RGB').crop(((100 if v in ('left','right') else 40),175,(270 if v in ('left','right') else 220),340)).resize((220,180),Image.Resampling.NEAREST)
        out.paste(cut,(220*x,210*y+30));d.text((220*x+3,210*y+5),f'{v} {i/20:.2f}s',font=font,fill='white')
out.save(ROOT/'entry_detail.jpg')
