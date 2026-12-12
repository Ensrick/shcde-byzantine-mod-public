"""All 16 native leather-rack replacements, local appearance review only.

Preserves the native wooden rack and platform. Native-derived art stays ignored.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageChops
import json,hashlib,numpy as np

HERE=Path(__file__).resolve().parent;ART=HERE/'review/rack_r1'
OUT=HERE/'_native/rack_r1';OUT.mkdir(parents=True,exist_ok=True)
SOURCE=HERE/'_native/armory';BG=(67,68,62,255)
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
SMALL=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',13)
REC={r['name']:r for r in json.loads((SOURCE/'manifest.json').read_text())['sprites']}
W,H=152,124;BASE=(8,14)
CENTERS=[(20+12*i,33+6*i) for i in range(8)]+[(38+12*i,23+6*i) for i in range(8)]

def polygon(points,size=(127,104)):
    m=Image.new('L',size);ImageDraw.Draw(m).polygon(points,fill=255);return m

def base_rack():
    im=Image.open(SOURCE/'anim_goods 129.png').convert('RGBA')
    clear=Image.new('L',im.size);ImageDraw.Draw(clear).rectangle((0,6,23,51),fill=255)
    base=im.copy();base.paste((0,0,0,0),(0,0,*im.size),clear)
    # Retain the existing main beam. The first garment obscures portions of
    # two front pegs; use the fully exposed third peg for both local repairs.
    spine=polygon([(17,7),(21,7),(112,52),(112,58),(18,13)])
    base.paste(im,(0,0),spine)
    peg=polygon([(23,36),(47,23),(51,26),(27,40),(23,38)])
    patch=Image.new('RGBA',im.size);patch.paste(im,(0,0),peg)
    base.alpha_composite(patch,(-24,-12));base.alpha_composite(patch,(-12,-6))
    canvas=Image.new('RGBA',(W,H));canvas.alpha_composite(base,BASE)
    canvas.save(OUT/'native_rack_clean_plate.png');clear.save(OUT/'first_garment_removal_mask.png')
    return canvas

def shadow_layer(count):
    source=Image.open(ART/'lamellar_rack_shadow.png').convert('RGBA')
    a=source.getchannel('A').point(lambda x:round(x*149/255))
    union=Image.new('L',(W,H))
    for cx,cy in CENTERS[:count]:
        # Floor remains at the native stand base when the neckline is seated
        # five pixels higher on the crossbar in the final fitting pass.
        lay=Image.new('L',(W,H));lay.paste(a,(cx-64,cy-64+5));union=ImageChops.lighter(union,lay)
    result=Image.new('RGBA',(W,H));result.putalpha(union)
    return result

def composed(count,base,prop):
    # Separate native wooden surfaces from the platform/ground for shadowing.
    floor=polygon([(12,63),(25,51),(114,91),(94,105)],base.size)
    floor=floor.transform(base.size,Image.Transform.AFFINE,(1,0,-BASE[0],0,1,-BASE[1]))
    arr=np.asarray(base);native_shadow=(arr[:,:,:3].max(2)<=5)&(arr[:,:,3]<220)
    wood=base.copy();wa=np.array(wood);wa[native_shadow]=0;wa[:,:,3][np.asarray(floor)>0]=0;wood=Image.fromarray(wa)
    # Preserve the native outer ground shadow. Additional garment shade is
    # confined to the stone platform; a free-standing projected shadow would
    # extend beyond the native stock display footprint and look detached.
    shade=shadow_layer(count)
    shade.putalpha(ImageChops.multiply(shade.getchannel('A'),floor))
    ground=base.copy();ground.alpha_composite(shade);ground.alpha_composite(wood)
    # Far row sits behind the spine; nearer row covers its own support pegs.
    far=Image.new('RGBA',(W,H))
    for i in range(8,min(count,16)):
        x,y=CENTERS[i];far.alpha_composite(prop,(x-32,y-32))
    # Retain the platform below far-row silhouettes, but its beam/posts in front.
    ground.alpha_composite(far);ground.alpha_composite(wood)
    for i in range(min(count,8)):
        x,y=CENTERS[i];ground.alpha_composite(prop,(x-32,y-32))
    return ground

def original(stage):
    rec=REC[f'anim_goods {128+stage:03}'];im=Image.open(HERE/rec['png']).convert('RGBA')
    assert hashlib.sha256((HERE/rec['png']).read_bytes()).hexdigest()==rec['sha256']
    first=REC['anim_goods 129']
    px=rec['pivot']['x']*rec['rect']['width'];py=(1-rec['pivot']['y'])*rec['rect']['height']
    x0=first['pivot']['x']*first['rect']['width'];y0=(1-first['pivot']['y'])*first['rect']['height']
    canvas=Image.new('RGBA',(W,H));canvas.alpha_composite(im,(BASE[0]+round(x0-px),BASE[1]+round(y0-py)))
    return canvas

def panel(im,scale=4):
    p=Image.new('RGBA',im.size,BG);p.alpha_composite(im)
    return p.convert('RGB').resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST)

def main():
    base=base_rack();prop=Image.open(ART/'lamellar_rack_native.png').convert('RGBA')
    frames=[];receipts=[]
    for count in range(1,17):
        im=composed(count,base,prop);im.save(OUT/f'lamellar_rack_stage_{count:02}.png')
        frame=Image.new('RGB',(W*4*2,H*4+85),BG[:3]);d=ImageDraw.Draw(frame)
        d.text((18,12),'Armory rack | native leather',font=FONT,fill='white')
        d.text((W*4+18,12),'Armory rack | lamellar candidate',font=FONT,fill='white')
        d.text((18,39),f'Stock appearance {count:02}/16 - near row first, then far row',font=SMALL,fill='#dedbc7')
        frame.paste(panel(original(count)),(0,70));frame.paste(panel(im),(W*4,70));frames.append(frame)
        receipts.append({'appearance_stage':count,'native_sprite':f'anim_goods {128+count:03}',
                         'prop_count':count,'alpha_bounds':im.getbbox(),'canvas':[W,H]})
    # Shared palette prevents background/color pulsing as storage fills.
    palette_source=Image.new('RGB',(frames[0].width*2,frames[0].height*2),BG[:3])
    for k,i in enumerate([0,7,8,15]):palette_source.paste(frames[i],((k%2)*frames[i].width,(k//2)*frames[i].height))
    pal=palette_source.quantize(colors=256)
    indexed=[im.quantize(palette=pal,dither=Image.Dither.NONE) for im in frames]
    indexed[0].save(OUT/'rack_fill_before_after.gif',save_all=True,append_images=indexed[1:],duration=[850]+[450]*14+[1400],loop=0,disposal=2,optimize=False)
    frames[15].save(OUT/'full_rack_before_after.png')
    contact=Image.new('RGB',(W*3*4,H*3*4+120),BG[:3]);d=ImageDraw.Draw(contact)
    for k in range(16):
        x=(k%4)*W*3;y=(k//4)*(H*3+30)
        im=Image.open(OUT/f'lamellar_rack_stage_{k+1:02}.png').convert('RGBA');contact.paste(panel(im,3),(x,y+24))
        d.text((x+10,y+2),f'Stock appearance {k+1:02}',font=SMALL,fill='white')
    contact.save(OUT/'all_16_stages.png')
    samples=Image.new('RGB',(W*4*2,H*4*2+100),BG[:3]);d=ImageDraw.Draw(samples)
    for k,n in enumerate([1,8,9,16]):
        x=(k%2)*W*4;y=(k//2)*(H*4+50)
        im=Image.open(OUT/f'lamellar_rack_stage_{n:02}.png').convert('RGBA');samples.paste(panel(im),(x,y+40));d.text((x+18,y+10),f'Lamellar | appearance {n:02}/16',font=FONT,fill='white')
    samples.save(OUT/'rack_fill_samples.png')
    (HERE/'rack_r1_composite_receipt.json').write_text(json.dumps({'status':'Storage-art review candidate, not installed','native_clean_plate':'anim_goods 129 with first leather garment removed; obscured first two front peg sections repaired from the fully exposed third native peg','native_base_offset':BASE,'canvas':[W,H],'centers':CENTERS,'stages':receipts,'ground_shadow':'Original outer rack shadow retained; projected garment shade at alpha 149 confined to stone platform, floor one metre beneath original fitting origin and shadow retained at that floor after 5px collar seating; approximate native lighting match','counts_note':'Appearance sequence only, not verified resource quantities'},indent=2))
    (OUT/'index.html').write_text('''<!doctype html><meta charset="utf-8"><title>Lamellar in the Armory</title><style>body{background:#292c28;color:#ededdf;font:17px system-ui;max-width:1220px;margin:28px auto;padding:0 22px}img{max-width:100%;height:auto}p{max-width:930px;line-height:1.5}h2{margin-top:32px}</style><h1>Lamellar armor on the Armory rack</h1><p>The approved lamellar chest and shoulder plates hang upright on the existing wooden rack. Its steel finish and compact depth are retained. Near-side positions fill first, followed by the far side.</p><h2>Rack filling — native and replacement</h2><p>This GIF steps through the 16 stock appearances; it is not an in-game motion cycle.</p><img src="rack_fill_before_after.gif"><h2>Full rack comparison</h2><img src="full_rack_before_after.png"><h2>First, near-side full, far-side start, complete</h2><img src="rack_fill_samples.png"><p>First local appearance candidate; no game installation. Original native rack/platform with local clean-plate repair. Viking lamellar armor by nordwar, CC BY 4.0.</p>''',encoding='utf-8')
    print('Rack review:',OUT/'index.html')

if __name__=='__main__':main()
