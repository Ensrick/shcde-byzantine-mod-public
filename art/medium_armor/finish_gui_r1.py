"""Native-size Medium armor icon states from the approved garment render."""
from pathlib import Path
import hashlib,json,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageFont

HERE=Path(__file__).resolve().parent;OUT=HERE/'review/gui_r1'
REF=HERE/'_native/gui_reference';LOCAL=HERE/'_native/gui_r1';LOCAL.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(HERE.parent/'hoplite/sprites'))
from finish_sprites import finish_body
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
SMALL=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',13)
BG=(61,57,52,255)

def panel(im,scale=1):
    p=Image.new('RGBA',im.size,BG);p.alpha_composite(im)
    return p.convert('RGB').resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST)

def fit(raw):
    box=raw.getchannel('A').point(lambda a:255 if a>=16 else 0).getbbox();assert box
    l,t,r,b=box;piece=raw.crop((l-1,t-1,r+1,b+1))
    scale=min(82/piece.height,84/piece.width);size=(round(piece.width*scale),round(piece.height*scale))
    piece=piece.resize(size,Image.Resampling.LANCZOS)
    out=Image.new('RGBA',(100,100));out.alpha_composite(piece,((100-size[0])//2,6+(82-size[1])//2))
    return finish_body(out,midtone_gamma=1,saturation=1,sharp_amount=.65)

def shadow(model):
    alpha=model.getchannel('A').filter(ImageFilter.GaussianBlur(1.4)).point(lambda a:round(a*.58))
    out=Image.new('RGBA',model.size);layer=Image.new('RGBA',model.size,(0,0,0,0));layer.putalpha(alpha)
    out.alpha_composite(layer,(2,3));return out

def hover(model):
    a=np.array(model);a[:,:,:3]=np.clip(a[:,:,:3].astype(float)*1.16+2,0,255).astype('uint8')
    return Image.fromarray(a)

def main():
    records=[]
    for angle in ['front','quarter']:
        model=fit(Image.open(OUT/f'{angle}_raw.png').convert('RGBA'))
        for state,body in [('normal',model),('hover',hover(model))]:
            im=shadow(model);im.alpha_composite(body);file=OUT/f'{angle}_{state}.png';im.save(file)
            records.append({'view':angle,'state':state,'size':list(im.size),'alpha_bounds':im.getbbox(),'sha256':hashlib.sha256(file.read_bytes()).hexdigest()})
        assert np.array_equal(np.array(Image.open(OUT/f'{angle}_normal.png'))[:,:,3],np.array(Image.open(OUT/f'{angle}_hover.png'))[:,:,3])
    for state in ['normal','hover']:
        im=Image.open(OUT/f'quarter_{state}.png').convert('RGBA');im.save(OUT/f'medium_armor_{state}.png')
        im.resize((50,50),Image.Resampling.LANCZOS).save(OUT/f'medium_armor_{state}_50.png')
    # Isolated art proof contains only source-derived Medium armor pixels.
    solo=Image.new('RGB',(760,445),BG[:3]);d=ImageDraw.Draw(solo)
    for j,(name,label) in enumerate([('front_normal','Front'),('quarter_normal','Slight turn'),('quarter_hover','Hover')]):
        im=Image.open(OUT/f'{name}.png').convert('RGBA')
        solo.paste(panel(im,2),(j*250+20,50));d.text((j*250+20,18),label,font=FONT,fill='white')
        tiny=im.resize((50,50),Image.Resampling.LANCZOS);solo.paste(panel(tiny),(j*250+95,290))
        d.text((j*250+70,350),'50px in the GUI',font=SMALL,fill='#ddd0bb')
    d.text((20,400),'Same approved armor, shoulders and original skirt. GUI lighting only.',font=SMALL,fill='#ddd0bb')
    solo.save(OUT/'icon_views.png')
    # Comparison with original game pixels stays in ignored local review.
    native=HERE.parent/'lamellar/reference_native'
    items=[('Leather',native/'leather_normal.png'),('Medium',OUT/'medium_armor_normal.png'),('Heavy',native/'heavy_normal.png'),('Medium hover',OUT/'medium_armor_hover.png')]
    sheet=Image.new('RGB',(800,380),BG[:3]);d=ImageDraw.Draw(sheet)
    for j,(label,path) in enumerate(items):
        im=Image.open(path).convert('RGBA');sheet.paste(panel(im,1),(j*200+50,45))
        tiny=im.resize((50,50),Image.Resampling.LANCZOS);sheet.paste(panel(tiny),(j*200+75,215))
        d.text((j*200+20,13),label,font=FONT,fill='white');d.text((j*200+30,165),'100px source',font=SMALL,fill='#ddd0bb')
        d.text((j*200+30,290),'50px GUI display',font=SMALL,fill='#ddd0bb')
    d.text((20,344),'GUI candidate — normal and hover keep identical silhouettes.',font=SMALL,fill='#ddd0bb')
    sheet.save(LOCAL/'native_armor_comparison.png')
    (HERE/'gui_r1_icon_receipt.json').write_text(json.dumps({'status':'GUI icon R1 review pending','icons':records,
        'selected_view':'quarter (18 degrees)','display_name':'Medium armor','canvas':[100,100],'native_display':[50,50],
        'hover':'1.16x + 2 RGB, identical silhouette and unchanged shadow',
        'finishing':'82px garment height, aspect retained; alpha-preserving interior sharp_amount 0.65; same source materials',
        'source':'Approved Nordwar garment, not rejected procedural lamellar','installed':False},indent=2))
    print('GUI icon states and native-size comparison ready.')

if __name__=='__main__':main()
