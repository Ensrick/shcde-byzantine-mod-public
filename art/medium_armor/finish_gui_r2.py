"""Full-canvas GUI icon downsampling: torso and shoulders, no image cropping."""
from pathlib import Path
import hashlib,json
import numpy as np
from PIL import Image,ImageDraw
from finish_gui_r1 import finish_body,shadow,hover,panel,FONT,SMALL,BG

HERE=Path(__file__).resolve().parent
OUT=HERE/'review/gui_r2';LOCAL=HERE/'_native/gui_r2'
RECEIPT=HERE/'gui_r2_icon_receipt.json';REVISION='R2'
LOCAL.mkdir(parents=True,exist_ok=True)

def bounds(im):
    alpha=np.array(im.getchannel('A'))
    assert not (alpha[0,:].any() or alpha[-1,:].any() or alpha[:,0].any() or alpha[:,-1].any()), 'Clipped alpha at canvas edge'
    box=im.getchannel('A').getbbox();assert box
    return {'alpha_bounds':box,'clear_margin_ltrb':[box[0],box[1],im.width-box[2],im.height-box[3]]}

def main():
    records=[]
    for view in ['front','quarter']:
        raw=Image.open(OUT/f'{view}_raw.png').convert('RGBA')
        raw_bounds=bounds(raw)
        assert min(raw_bounds['clear_margin_ltrb'])>=38
        model=finish_body(raw.resize((100,100),Image.Resampling.LANCZOS),midtone_gamma=1,saturation=1,sharp_amount=.65)
        for state,body in [('normal',model),('hover',hover(model))]:
            im=shadow(model);im.alpha_composite(body)
            path=OUT/f'{view}_{state}.png';im.save(path)
            records.append({'view':view,'state':state,'size':list(im.size),**bounds(im),'raw':raw_bounds,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
        assert np.array_equal(np.array(Image.open(OUT/f'{view}_normal.png'))[:,:,3],np.array(Image.open(OUT/f'{view}_hover.png'))[:,:,3])
    for state in ['normal','hover']:
        im=Image.open(OUT/f'quarter_{state}.png').convert('RGBA');im.save(OUT/f'medium_armor_{state}.png')
        tiny=im.resize((50,50),Image.Resampling.LANCZOS);tiny.save(OUT/f'medium_armor_{state}_50.png')
        records.append({'view':'quarter','state':state,'size':[50,50],**bounds(tiny)})
    assert np.array_equal(np.array(Image.open(OUT/'medium_armor_normal_50.png'))[:,:,3],np.array(Image.open(OUT/'medium_armor_hover_50.png'))[:,:,3])
    solo=Image.new('RGB',(760,445),BG[:3]);d=ImageDraw.Draw(solo)
    for j,(name,label) in enumerate([('front_normal','Front'),('quarter_normal','Slight turn'),('quarter_hover','Hover')]):
        im=Image.open(OUT/f'{name}.png').convert('RGBA')
        solo.paste(panel(im,2),(j*250+20,50));d.text((j*250+20,18),label,font=FONT,fill='white')
        tiny=im.resize((50,50),Image.Resampling.LANCZOS);solo.paste(panel(tiny),(j*250+95,290))
        d.text((j*250+70,350),'50px in the GUI',font=SMALL,fill='#ddd0bb')
    d.text((20,400),'Torso and complete shoulders. Full render canvas retained; nothing cropped.',font=SMALL,fill='#ddd0bb')
    solo.save(OUT/'icon_views.png')
    native=HERE.parent/'lamellar/reference_native'
    items=[('Leather',native/'leather_normal.png'),('Medium',OUT/'medium_armor_normal.png'),('Heavy',native/'heavy_normal.png'),('Medium hover',OUT/'medium_armor_hover.png')]
    sheet=Image.new('RGB',(800,380),BG[:3]);d=ImageDraw.Draw(sheet)
    for j,(label,path) in enumerate(items):
        im=Image.open(path).convert('RGBA');sheet.paste(panel(im),(j*200+50,45))
        sheet.paste(panel(im.resize((50,50),Image.Resampling.LANCZOS)),(j*200+75,215))
        d.text((j*200+20,13),label,font=FONT,fill='white');d.text((j*200+30,165),'100px source',font=SMALL,fill='#ddd0bb')
        d.text((j*200+30,290),'50px GUI display',font=SMALL,fill='#ddd0bb')
    d.text((20,344),'Torso and shoulders, with clear margins in both normal and hover states.',font=SMALL,fill='#ddd0bb')
    sheet.save(LOCAL/'native_armor_comparison.png')
    RECEIPT.write_text(json.dumps({'status':f'GUI {REVISION} icon pending author review','icons':records,
        'selected_view':'quarter (18 degrees)','display_name':'Medium armor','canvas':[100,100],'native_display':[50,50],
        'image_crop':False,'finishing':'Full 400px canvas downsampled to 100px; alpha-preserving interior sharp_amount 0.65',
        'hover':'1.16x + 2 RGB, identical silhouette and unchanged shadow','installed':False},indent=2))
    print(REVISION,'front/quarter normal/hover and 50px states all retain clear alpha borders.')

if __name__=='__main__':main()
