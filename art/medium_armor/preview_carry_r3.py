"""R3 static carry review; immutable R2 native masks as the starting point."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageChops,ImageFont
import json,hashlib,numpy as np
from preview_carry_r2 import body,background,BG,FONT,NAMES

HERE=Path(__file__).resolve().parent
OUT=HERE/'review/carry_r3';LOCAL=HERE/'_native/carry_r3'
LOCAL.mkdir(parents=True,exist_ok=True)
OLD=HERE/'_native/carry_r2'
CENTERS=[(32,60),(46,60),(60,62),(58,65),(55,65),(45,64),(33,64),(30,64)]
FRONT_ARM=[(52,42),(58,47),(61,52),(61,54),(64,54),(66,59),(67,64),(68,69),
           (65,71),(63,69),(63,65),(61,62),(59,59),(58,55),(55,54),(52,50)]
LIMITS={3:[(38,50),(54,50),(57,80),(38,84)],4:[(36,48),(51,48),(53,85),(34,85)],
        5:[(40,48),(52,48),(52,87),(39,87)],6:[(36,47),(52,47),(54,86),(36,86)]}

def fit():
    sheet=Image.new('RGB',(1320,930),BG[:3]);checks=[]
    for f in range(8):
        native=body(128+f);arr=np.asarray(native)
        mask=Image.open(OLD/f'shield_remove_f{f}_phase0.png').convert('L')
        foreground=Image.open(OLD/f'arm_keep_f{f}_phase0.png').convert('L')
        if f==3:
            # Remove the old shield's low, near-black rim exposed by narrowing.
            ImageDraw.Draw(mask).polygon([(59,72),(72,70),(72,87),(55,88),(55,83)],fill=255)
            foreground=Image.new('L',native.size);ImageDraw.Draw(foreground).polygon(FRONT_ARM,fill=255)
            keep=np.array(foreground)
            blue=(arr[:,:,2].astype(float)>arr[:,:,0]*1.15)&(arr[:,:,2].astype(float)>arr[:,:,1]*1.02)
            keep[blue]=0
            warm=(arr[:,:,0].astype(float)>arr[:,:,2]*1.15)&(arr[:,:,0].astype(float)>=arr[:,:,1])
            keep[55:][~warm[55:]]=0
            foreground=Image.fromarray(keep)
        clean=native.copy();clean.paste((0,0,0,0),(0,0,110,146),mask)
        if f in LIMITS:
            region=Image.new('L',native.size);ImageDraw.Draw(region).polygon(LIMITS[f],fill=255)
            clean.paste(body(f),(0,0),ImageChops.multiply(mask,region))
        prop=Image.open(OUT/f'carry_f{f}_native.png').convert('RGBA')
        layer=Image.new('RGBA',native.size);cx,cy=CENTERS[f];layer.alpha_composite(prop,(cx-32,cy-32))
        if f in [0,1,2,7]:result=layer.copy();result.alpha_composite(clean)
        else:result=clean.copy();result.alpha_composite(layer)
        arm=Image.new('RGBA',native.size);arm.paste(native,(0,0),foreground);result.alpha_composite(arm)
        result.save(LOCAL/f'carry_f{f}_phase0.png');foreground.save(LOCAL/f'arm_keep_f{f}_phase0.png')
        mask.save(LOCAL/f'shield_remove_f{f}_phase0.png')
        clean.save(LOCAL/f'worker_without_prop_f{f}.png');layer.save(LOCAL/f'placed_prop_f{f}.png')
        tile=background(result.crop((0,20,110,135)),3)
        x=(f%4)*330;y=(f//4)*450
        sheet.paste(tile,(x,y+40));ImageDraw.Draw(sheet).text((x+10,y+12),f'{f}: {NAMES[f]}',font=FONT,fill='white')
        a=np.asarray(prop);opaque=a[:,:,3]>200;values=a[:,:,:3][opaque]
        assert prop.size==(64,64) and result.size==(110,146)
        b=prop.getbbox();assert b and min(b[:2])>0 and max(b[2:])<64
        checks.append({'facing':f,'center':CENTERS[f], 'alpha_bounds':b,
                       'opaque_pixels':int(opaque.sum()),'mean_rgb':float(values.mean()),
                       'near_white_pixels_all_channels_250':int(np.all(values>=250,axis=1).sum()),
                       'foreground_pixels':int(np.count_nonzero(np.asarray(foreground)))})
    ImageDraw.Draw(sheet).text((12,907),'R3: brighter steel, flatter carried shape, front arm fit corrected | Static phase 0 review',font=FONT,fill='white')
    sheet.save(LOCAL/'carry_fit_eight_directions.png')
    return checks

def comparisons():
    sheet=Image.new('RGB',(1320,830),BG[:3])
    # Entire shoulder-to-hand chain and complete worker, same native pose.
    for row,f in enumerate([3,5]):
        for col,(folder,label) in enumerate([(OLD,'Before R2'),(LOCAL,'After R3')]):
            im=Image.open(folder/f'carry_f{f}_phase0.png').convert('RGBA')
            crop=im.crop((15,27,83,110))
            tile=background(crop,4)
            sheet.paste(tile,(col*330,row*400+42))
            ImageDraw.Draw(sheet).text((col*330+10,row*400+12),NAMES[f]+' | '+label,font=FONT,fill='white')
        for col,(file,label) in enumerate([(OUT/f'flat_old_material_f{f}.png','Flatter shape, old steel'),(OUT/f'carry_f{f}_detail.png','Flatter shape, new steel')]):
            im=Image.open(file).convert('RGBA').resize((300,300),Image.Resampling.LANCZOS)
            tile=Image.new('RGBA',(300,300),BG);tile.alpha_composite(im)
            sheet.paste(tile.convert('RGB'),(660+col*330,row*400+42))
            ImageDraw.Draw(sheet).text((670+col*330,row*400+12),label,font=FONT,fill='white')
    ImageDraw.Draw(sheet).text((12,809),'Worker pose and lighting unchanged | Material comparison uses identical flattened geometry',font=FONT,fill='white')
    sheet.save(LOCAL/'before_after_front_side.png')
    # Native pixel size plus 4x enlargement for the shine/contact review.
    strip=Image.new('RGB',(1320,360),BG[:3])
    for i,f in enumerate([3,4,5]):
        im=Image.open(LOCAL/f'carry_f{f}_phase0.png').convert('RGBA')
        strip.paste(background(im),(i*440+8,55))
        strip.paste(background(im.crop((20,35,80,92)),4),(i*440+170,50))
        ImageDraw.Draw(strip).text((i*440+12,15),NAMES[f]+' | 1x and 4x',font=FONT,fill='white')
    strip.save(LOCAL/'native_scale_strip.png')

def props():
    sheet=Image.new('RGB',(1200,760),BG[:3]);frames=[]
    for f in range(8):
        im=Image.open(OUT/f'carry_f{f}_detail.png').convert('RGBA')
        x=(f%4)*300;y=(f//4)*380
        small=im.resize((285,285),Image.Resampling.LANCZOS);sheet.paste(small,(x+7,y+25),small)
        tiny=Image.open(OUT/f'carry_f{f}_native.png').convert('RGBA');sheet.paste(tiny,(x+120,y+305),tiny)
        ImageDraw.Draw(sheet).text((x+10,y+8),f'{f}: {NAMES[f]}',font=FONT,fill='white')
        frame=background(im);ImageDraw.Draw(frame).text((12,12),NAMES[f]+' | R3 flatter / shinier',font=FONT,fill='white')
        frames.append(frame)
    sheet.save(OUT/'eight_direction_review.png')
    frames[0].save(OUT/'sideways_turnaround.gif',save_all=True,append_images=frames[1:],duration=650,loop=0,disposal=2)

def page():
    (LOCAL/'index.html').write_text('''<!doctype html><meta charset="utf-8"><title>Lamellar carry R3</title>
<style>body{background:#252728;color:#ededeb;font:17px system-ui;max-width:1320px;margin:30px auto;padding:0 22px}img{max-width:100%;height:auto}p{max-width:950px;line-height:1.5}h2{margin-top:36px}</style>
<h1>Lamellar carry — flatter and shinier</h1><p>Brighter steel with slightly sharper highlights, a slimmer front-to-back shape, and the front-view armor tucked closer to his torso so his forearm lies around the outside. The original arm pose is preserved.</p>
<h2>Before and after</h2><img src="before_after_front_side.png">
<h2>All eight carry directions</h2><img src="carry_fit_eight_directions.png">
<h2>Native size and enlarged</h2><img src="native_scale_strip.png">
<h2>Sideways armor</h2><img src="../../review/carry_r3/sideways_turnaround.gif"><img src="../../review/carry_r3/eight_direction_review.png">
<p>Static phase-0 review. Full walking-frame masks and old shield shadow cleanup remain. The workbench is unchanged. Source: Viking lamellar armor by nordwar, CC BY 4.0. No game installation.</p>''',encoding='utf-8')

if __name__=='__main__':
    checks=fit();comparisons();props();page()
    with Image.open(OUT/'sideways_turnaround.gif') as gif:
        assert gif.n_frames==8
        for f in range(8):gif.seek(f);gif.load()
    (HERE/'carry_r3_validation.json').write_text(json.dumps({'static_checks':checks,'front_arm_polygon':FRONT_ARM,
        'front_translation_px':[-6,0],'depth_scale':.7,'gif_frames_decoded':8,
        'full_walking_review':False,'source_worker_pose_edited':False},indent=2))
    print('R3 preview saved:',LOCAL/'index.html')
