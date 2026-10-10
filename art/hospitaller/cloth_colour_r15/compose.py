"""Native RGB, decoded panel checks, matched material sheets and copy readback."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent
PALETTE=HERE.parents[1]/'sentinel/review/team_palette_r64/native_palette.json'


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--raw',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--publish',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    r=json.loads((a.raw/'render.json').read_text())
    assert r['palette_sha256']==sha(PALETTE)
    palette=json.loads(PALETTE.read_text())['colours']
    colours={c['index']:np.array(c['rgb']) for c in palette}
    panels={}
    metrics=[]
    for variant in ('before','after'):
        for state in ('clothed','bare'):
            for view in r['views']:
                mask=np.array(Image.open(a.raw/f'{variant}_red_{state}_mask_{view}.png').convert('RGBA'))
                roles=np.array(Image.open(a.raw/f'{variant}_red_{state}_roles_{view}.png').convert('RGBA'))
                if variant=='after':
                    for kind,current in (('mask',mask),('roles',roles)):
                        previous=np.array(Image.open(a.raw/f'before_red_{state}_{kind}_{view}.png').convert('RGBA'))
                        assert np.array_equal(current,previous),(kind,state,view,'material mask drift')
                for i in range(1,9):
                    team='red' if i==1 else 'black' if i==6 else 'blue'
                    neutral=np.array(Image.open(a.raw/f'{variant}_{team}_{state}_neutral_{view}.png').convert('RGBA'))
                    assert np.array_equal(neutral[:,:,3],mask[:,:,3]),'Alpha drift'
                    y,x=np.where(neutral[:,:,3]>8)
                    assert len(x)>300 and min(x.min(),y.min(),neutral.shape[1]-1-x.max(),neutral.shape[0]-1-y.max())>=4
                    tinted=neutral.copy()
                    coverage=mask[:,:,:1]/255.
                    tinted[:,:,:3]=np.rint(tinted[:,:,:3]*(1-coverage+coverage*colours[i])).clip(0,255).astype('uint8')
                    assert np.array_equal(tinted[mask[:,:,0]==0],neutral[mask[:,:,0]==0]),'Zero-mask tint mutation'
                    canvas=Image.new('RGBA',Image.fromarray(tinted).size,(216,224,227,255))
                    canvas.alpha_composite(Image.fromarray(tinted))
                    panels[variant,i,state,view]=canvas.convert('RGB')
                    if i in (1,2,6) and state=='clothed':
                        stats={}
                        for channel,role in enumerate(('coat','cloak','mantle')):
                            region=(roles[:,:,channel]>240)&(neutral[:,:,3]>250)
                            measured=region.sum()>40
                            stats[role]=dict(pixels=int(region.sum()),measured=bool(measured),
                                mean_rgb=tinted[:,:,:3][region].mean(0).tolist() if measured else None,
                                median_rgb=np.median(tinted[:,:,:3][region],axis=0).tolist() if measured else None)
                        metrics.append(dict(variant=variant,team=i,view=view,regions=stats))
    # Quantify the actual render change; this is not an absolute visual-quality threshold.
    changes=[]
    for before in [m for m in metrics if m['variant']=='before']:
        after=next(m for m in metrics if m['variant']=='after' and m['team']==before['team'] and m['view']==before['view'])
        changes.append(dict(team=before['team'],view=before['view'],
            mean_brightness_ratio={role:float(np.mean(after['regions'][role]['mean_rgb'])/np.mean(values['mean_rgb']))
                for role,values in before['regions'].items() if values['measured'] and after['regions'][role]['measured']}))
    red=[x for x in changes if x['team']==1]
    coat=[x['mean_brightness_ratio']['coat'] for x in red if 'coat' in x['mean_brightness_ratio']]
    paired=[x['mean_brightness_ratio'] for x in red if {'coat','cloak'}<=x['mean_brightness_ratio'].keys()]
    assert len(coat)>=3 and all(v>1.03 for v in coat),'Actual red lift absent'
    assert len(paired)>=2 and all(x['cloak']>x['coat'] for x in paired),'Outer balance absent'
    title=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',25)
    label=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
    published=[]

    def sheet(filename,heading,cells,columns):
        rows=(len(cells)+columns-1)//columns
        image=Image.new('RGB',(columns*490,rows*616+70),(243,246,247))
        draw=ImageDraw.Draw(image)
        draw.text((15,12),heading,font=title,fill='#24343b')
        for j,(key,text) in enumerate(cells):
            x,y=(j%columns)*490+5,(j//columns)*616+60
            draw.text((x+5,y),text,font=label,fill='#24343b')
            image.paste(panels[key],(x,y+25))
        path=a.out/filename
        image.save(path)
        assert Image.open(path).size==image.size
        destination=a.publish/path.name
        assert not destination.exists(),'Refuse published overwrite'
        shutil.copy2(path,destination)
        assert sha(path)==sha(destination)
        published.append(dict(path=str(path),published=str(destination),sha256=sha(path),dimensions=list(image.size)))

    views=('front','right','quarter','rear')
    sheet('Crusader_Cloth_Colour_R15_Red_Before_After.png','R14 before / R15 lighter red and matched outer cloth',
        [((v,1,'clothed',view),v.title()+' / '+view.title()) for v in ('before','after') for view in views],4)
    sheet('Crusader_Cloth_Colour_R15_Angles.png','R15 native red / same frozen pose / cloak and mantle ON and OFF',
        [(('after',1,s,v),s.title()+' / '+v.title()) for s in ('clothed','bare') for v in views],4)
    names={1:'Red',2:'Blue',3:'Orange',4:'Yellow',5:'Purple',6:'Black',7:'Cyan',8:'Green'}
    sheet('Crusader_Cloth_Colour_R15_Teams.png','R15 / all eight native RGB colours / deep-black dye preserved',
        [(('after',i,'clothed',view),names[i]+' / '+view.title()) for i in range(1,9) for view in ('front','quarter')],4)
    sheet('Crusader_Cloth_Colour_R15_Blue_Black_Before_After.png','Blue and black / red-only lift disabled / outer-cloth balance only',
        [((v,i,'clothed',view),names[i]+' / '+v.title()+' / '+view.title()) for i in (2,6) for v in ('before','after') for view in ('front','rear')],4)
    # Reduced readability proof, not a sprite export or measured installed scale.
    strip=Image.new('RGB',(1000,550),(243,246,247))
    draw=ImageDraw.Draw(strip)
    draw.text((15,12),'Game camera / 96px character-height preview and 4x / not exported sprites',font=title,fill='#24343b')
    for j,variant in enumerate(('before','after')):
        panel=panels[variant,1,'clothed','game']
        alpha=np.array(Image.open(a.raw/f'{variant}_red_clothed_neutral_game.png'))[:,:,3]
        y,x=np.where(alpha>8)
        crop=panel.crop((x.min()-2,y.min()-2,x.max()+3,y.max()+3))
        small=crop.resize((round(crop.width*96/crop.height),96),Image.Resampling.LANCZOS)
        base=20+j*490
        draw.text((base,65),variant.title(),font=label,fill='#24343b')
        strip.paste(small,(base,105))
        strip.paste(small.resize((small.width*4,384),Image.Resampling.NEAREST),(base+90,105))
    path=a.out/'Crusader_Cloth_Colour_R15_Readability.png'
    strip.save(path)
    destination=a.publish/path.name
    assert not destination.exists()
    shutil.copy2(path,destination)
    assert sha(path)==sha(destination)
    published.append(dict(path=str(path),published=str(destination),sha256=sha(path),dimensions=list(strip.size)))
    (a.out/'media.json').write_text(json.dumps(dict(render_sha256=sha(a.raw/'render.json'),
        candidate_sha256=r['source_sha256'],native_rgb={i:c.tolist() for i,c in colours.items()},
        mask_alpha_exact=True,zero_mask_tint_exact=True,metrics=metrics,changes=changes,
        published=published,author_verdict='pending',static_material_review=True),indent=2)+'\n')
    print('PUBLISHED NATIVE MATERIAL REVIEW',json.dumps(published),flush=True)
    print('ACTUAL RED CHANGE',json.dumps(red),flush=True)


if __name__=='__main__':
    main()
