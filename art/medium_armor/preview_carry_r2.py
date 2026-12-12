"""Review page for the shouldered lamellar and local native carry proof.

Native-derived pixels stay under ignored _native/. Original extraction is read-only.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json
import numpy as np

HERE=Path(__file__).resolve().parent
OUT=HERE/'review/carry_r2'; LOCAL=HERE/'_native/carry_r2'
LOCAL.mkdir(parents=True,exist_ok=True)
RECORDS={r['name']:r for r in json.loads((HERE/'_native/manifest.json').read_text())['sprites']}
FONT=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',15)
SMALL=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',11)
BG=(77,76,70,255)
NAMES=['Right-back','Right','Right-front','Front','Left-front','Left','Left-back','Back']

def body(slot, alt=False):
    rec=RECORDS[f'body_armourer-{slot}'+('x' if alt else '')]
    im=Image.open(HERE/rec['png']).convert('RGBA')
    out=Image.new('RGBA',(110,146))
    x=round(46-rec['pivot']['x']*rec['rect']['width'])
    y=round(112-(1-rec['pivot']['y'])*rec['rect']['height'])
    out.alpha_composite(im,(x,y))
    return out

def background(im, scale=1):
    bg=Image.new('RGBA',im.size,BG);bg.alpha_composite(im)
    return bg.convert('RGB').resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST)

def native_grid():
    sheet=Image.new('RGB',(880,660),BG[:3])
    for f in range(8):
        x=(f%4)*220;y=(f//4)*330
        im=background(body(128+f),2)
        d=ImageDraw.Draw(im)
        for i in range(0,110,10):
            d.line((i*2,0,i*2,292),fill=(90,91,85));d.text((i*2,2),str(i),font=SMALL,fill='yellow')
        for i in range(0,146,10):
            d.line((0,i*2,220,i*2),fill=(90,91,85));d.text((0,i*2),str(i),font=SMALL,fill='yellow')
        sheet.paste(im,(x,y+32));ImageDraw.Draw(sheet).text((x+4,y+8),f'f{f} {NAMES[f]}',font=FONT,fill='white')
    sheet.save(LOCAL/'mask_coordinate_reference.png')

def prop_sheets():
    sheet=Image.new('RGB',(1200,480),BG[:3])
    for n,name in enumerate(['front','three_quarter','back']):
        im=Image.open(OUT/f'upright_{name}.png').convert('RGBA')
        sheet.paste(im,(n*400,50),im)
        ImageDraw.Draw(sheet).text((n*400+15,16),name.replace('_',' ').title(),font=FONT,fill='white')
    ImageDraw.Draw(sheet).text((15,455),'Original chest unchanged + original matching shoulder plates | Nordwar | Candidate R2',font=FONT,fill='white')
    sheet.save(OUT/'shoulders_review.png')
    sheet=Image.new('RGB',(1200,760),BG[:3])
    frames=[]
    for f in range(8):
        x=(f%4)*300;y=(f//4)*380
        im=Image.open(OUT/f'carry_f{f}_detail.png').convert('RGBA').resize((285,285),Image.Resampling.LANCZOS)
        sheet.paste(im,(x+7,y+25),im)
        ImageDraw.Draw(sheet).text((x+10,y+8),f'{f}: {NAMES[f]}',font=FONT,fill='white')
        tiny=Image.open(OUT/f'carry_f{f}_native.png').convert('RGBA')
        sheet.paste(tiny,(x+120,y+305),tiny)
        fr=background(Image.open(OUT/f'carry_f{f}_detail.png').convert('RGBA'))
        ImageDraw.Draw(fr).text((12,12),NAMES[f]+' | sideways carry',font=FONT,fill='white')
        frames.append(fr)
    sheet.save(OUT/'eight_direction_review.png')
    frames[0].save(OUT/'sideways_turnaround.gif',save_all=True,append_images=frames[1:],duration=650,loop=0,disposal=2)

def hull(points):
    pts=sorted(set(points))
    def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    low=[];up=[]
    for p in pts:
        while len(low)>1 and cross(low[-2],low[-1],p)<=0:low.pop()
        low.append(p)
    for p in reversed(pts):
        while len(up)>1 and cross(up[-2],up[-1],p)<=0:up.pop()
        up.append(p)
    return low[:-1]+up[:-1]

def phase_zero_proof():
    """Explicit static fitting experiment; not a production mask solution."""
    from PIL import ImageFilter, ImageChops
    centers=[(32,60),(46,60),(60,62),(64,65),(55,65),(45,64),(33,64),(30,64)]
    # Native left forearm/hand silhouettes in the carry-pivot canvas.
    # These preserve original source pixels above the replacement prop.
    arms={
        2:[(57,47),(64,53),(68,60),(65,61),(61,56),(55,51)],
        3:[(56,47),(64,54),(68,60),(67,67),(63,67),(61,61),(56,58),(52,52)],
        4:[(47,43),(55,47),(59,53),(58,59),(58,65),(56,71),(55,75),(51,77),(49,76),(49,72),(52,68),(53,63),(53,59),(49,57),(46,51)],
        5:[(42,44),(50,44),(53,49),(52,58),(50,63),(48,68),(43,73),(40,77),(36,77),(34,75),(34,71),(38,69),(41,66),(44,61),(43,59),(42,54),(40,49)],
        6:[(40,44),(45,46),(45,52),(41,56),(40,61),(36,63),(33,67),(30,68),(28,72),(25,72),(23,69),(24,65),(28,62),(33,60),(34,56),(36,54),(36,49)],
        7:[(30,49),(36,48),(34,56),(28,62),(25,63),(24,60)],
    }
    sheet=Image.new('RGB',(1320,1020),BG[:3])
    masks=[]
    for f in range(8):
        original=body(128+f);empty=body(f)
        arr=np.asarray(original)
        blue=(arr[:,:,2].astype(float)>arr[:,:,0]*1.32)&(arr[:,:,2].astype(float)>arr[:,:,1]*1.06)&(arr[:,:,2]>40)&(arr[:,:,3]>30)
        blue[:43]=False;blue[88:]=False
        yy,xx=np.where(blue)
        mask=Image.new('L',original.size)
        if f in [0,1,2,7]:
            mask=Image.fromarray(blue.astype('uint8')*255).filter(ImageFilter.MaxFilter(3))
        else:
            ImageDraw.Draw(mask).polygon(hull(list(zip(xx.tolist(),yy.tolist()))),fill=255)
            mask=mask.filter(ImageFilter.MaxFilter(5))
        # Side-view shield rim is near black, outside the blue-key region.
        # This explicit phase-0 patch stays outside the worker silhouette.
        if f==1:
            ImageDraw.Draw(mask).polygon([(54,47),(70,47),(72,66),(54,66)],fill=255)
            ImageDraw.Draw(mask).rectangle((57,64,75,72),fill=255)
        if f==5:
            ImageDraw.Draw(mask).rectangle((63,76,74,87),fill=255)
        foreground=Image.new('L',original.size)
        if f in arms:ImageDraw.Draw(foreground).polygon(arms[f],fill=255)
        keep=np.array(foreground)
        keep[blue]=0
        if f in [4,5,6]:
            warm=(arr[:,:,0].astype(float)>arr[:,:,2]*1.2)&(arr[:,:,0].astype(float)>arr[:,:,1]*.96)
            cutoff={4:60,5:64,6:61}[f]
            keep[cutoff:][~warm[cutoff:]]=0
        foreground=Image.fromarray(keep)
        # Complete shield removal; recover only potentially exposed body from
        # the same-phase native empty walk, restricted to the body silhouette.
        clean=original.copy();clean.paste((0,0,0,0),(0,0,110,146),mask)
        if f in [3,4,5,6]:
            body_limit=Image.new('L',original.size)
            limits={3:[(38,50),(54,50),(57,80),(38,84)],
                    4:[(36,48),(51,48),(53,85),(34,85)],
                    5:[(40,48),(52,48),(52,87),(39,87)],
                    6:[(36,47),(52,47),(54,86),(36,86)]}
            ImageDraw.Draw(body_limit).polygon(limits[f],fill=255)
            restore=ImageChops.multiply(mask,body_limit)
            clean.paste(empty,(0,0),restore)
        prop=Image.open(OUT/f'carry_f{f}_native.png').convert('RGBA')
        layer=Image.new('RGBA',original.size)
        cx,cy=centers[f];layer.alpha_composite(prop,(cx-32,cy-32))
        if f in [0,1,2,7]:
            result=layer;result.alpha_composite(clean)
        else:
            result=clean;result.alpha_composite(layer)
        arm=Image.new('RGBA',original.size);arm.paste(original,(0,0),foreground)
        result.alpha_composite(arm)
        result.save(LOCAL/f'carry_f{f}_phase0.png')
        mask.save(LOCAL/f'shield_remove_f{f}_phase0.png')
        foreground.save(LOCAL/f'arm_keep_f{f}_phase0.png')
        x=(f%4)*330;y=(f//4)*510
        im=background(result,3);sheet.paste(im,(x,y+45))
        ImageDraw.Draw(sheet).text((x+12,y+15),f'{f}: {NAMES[f]}',font=FONT,fill='white')
        masks.append({'facing':f,'prop_center':centers[f],'shield_pixels':int(np.count_nonzero(np.asarray(mask))),
                      'forearm_polygon':arms.get(f,[]),'depth':'behind body' if f in [0,1,2,7] else 'in front of torso, behind arm'})
    ImageDraw.Draw(sheet).text((12,1000),'Static fit proof | Source worker pixels retained | Full animated masks and shadow replacement pending',font=FONT,fill='white')
    sheet.save(LOCAL/'carry_fit_eight_directions.png')
    (LOCAL/'composite_receipt.json').write_text(json.dumps({'status':'Static phase-0 trial, not final or installed','facings':masks,
        'unresolved':'Frame-by-frame occlusion, restored body consistency, old prop shadow, team masks, animated prop motion'},indent=2))

def review_page():
    html='''<!doctype html><meta charset="utf-8"><title>Medium armor — sideways carry R2</title>
<style>body{background:#232629;color:#eef0ec;font:17px system-ui;margin:32px auto;max-width:1320px;padding:0 24px}h1{font-size:30px}h2{font-size:23px;margin-top:36px}p{max-width:920px;line-height:1.55}img{max-width:100%;height:auto;border-radius:6px}a{color:#b6dbff}.pair{display:flex;gap:24px;align-items:start;flex-wrap:wrap}.pair img{max-width:400px}.note{color:#c5c8c4}</style>
<h1>Medium armor — sideways carry</h1>
<p>The original lamellar chest now has its matching donor shoulder plates. The chest mesh, texture and UVs are unchanged. The neck points forward while the front panel faces outward under the Armorer’s left arm.</p>
<h2>First fit on the Armorer — all eight directions</h2>
<p class="note">Static phase 0, enlarged 3×. Native forearm and hand pixels are layered over the prop. This is an initial masking and placement test; the complete walking cycle and the old shield’s ground shadow still need work.</p>
<img src="carry_fit_eight_directions.png" alt="First static lamellar carry fit in eight directions">
<h2>Shoulder pieces</h2><img src="../../review/carry_r2/shoulders_review.png" alt="Upright shoulder fit front three-quarter back">
<h2>Sideways prop renders</h2><p>All eight views use the 30° game camera. The small image below each enlarged view shows the native pixel size.</p>
<img src="../../review/carry_r2/eight_direction_review.png" alt="Eight sideways lamellar renders">
<div class="pair"><img src="../../review/carry_r2/sideways_turnaround.gif" alt="Eight-view turnaround"><p>This GIF changes viewing direction; it is not the walking animation.<br><br>The workbench remains unchanged, per your decision. No game assets have been installed.<br><br><a href="https://sketchfab.com/3d-models/viking-lamellar-armor-297c2536534c4045aa0be028d10d39d4">Viking lamellar armor by nordwar</a> · CC BY 4.0.</p></div>'''
    (LOCAL/'index.html').write_text(html,encoding='utf-8')

if __name__=='__main__':
    native_grid()
    if (OUT/'carry_f7_native.png').exists():
        prop_sheets()
        phase_zero_proof()
        review_page()
