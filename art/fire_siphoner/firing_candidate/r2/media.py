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
             'previous_failure':'123 side-view frames/holds cropped or touched the canvas. Reframed by wider aspect; orthographic scale, camera direction and motion unchanged.',
             'limitations':['Alpha-edge check certifies framing for these sampled render pixels, not an anatomical or animation-quality pass.']}
    (HERE/'framing.json').write_text(json.dumps(framing,indent=2)+'\n')
    assert not report,('Review crops must be fixed',len(report))
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)
views=('front','left','right','rear','quarter')
donor=HERE.parents[2]/'reference_workflow/cases/fire-siphoner-step-aim-20261003/donor_walk'
im=Image.open(donor/'Walk_Loop_multiview.gif');frames=[]
for i in range(im.n_frames):
    im.seek(i);frames.append(im.convert('RGB'))
for k in range(0,len(frames),4):
    part=frames[k:k+4];out=Image.new('RGB',(part[0].width,sum(f.height for f in part)))
    for j,f in enumerate(part):out.paste(f,(0,j*f.height))
    out.save(donor/f'Walk_Loop_all_frames_{k//4}.jpg')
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
    # Actual skin around the knees, same camera, matching source/candidate phases.
    out=Image.new('RGB',(210*7,205*2),(35,36,40));d=ImageDraw.Draw(out)
    for y,mode in enumerate(('original',FINAL)):
        for x,i in enumerate((0,4,8,12,16,20,24)):
            im=panel(ROOT/mode/'middle/quarter'/f'{i:03d}.png',mode)
            im=im.crop((50,188,230,360)).resize((210,175))
            out.paste(im,(210*x,205*y+30));d.text((210*x+3,205*y+3),f'{mode} {i/20:.2f}s',font=font,fill='white')
    out.save(ROOT/'knee_before_after.jpg')
for variant in ('low','high'):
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
