"""Longer, clearer rack review. R1 layout/base and all previous previews stay intact."""
from pathlib import Path
import sys,json,hashlib
from PIL import Image,ImageDraw
import numpy as np
import preview_rack_r1 as rack

HERE=Path(__file__).resolve().parent;ART=HERE/'review/rack_r2'
OUT=HERE/'_native/rack_r2';OUT.mkdir(parents=True,exist_ok=True)
OLD=HERE/'_native/rack_r1'
sys.path.insert(0,str(HERE.parent/'hoplite/sprites'))
from finish_sprites import finish_body

def finish_prop():
    raw=Image.open(ART/'lamellar_rack_native.png').convert('RGBA')
    # Existing alpha-preserving, interior-only sprite finisher. No saturation
    # or gamma change: only bounded local contrast, maximum +/- 8/255 luma.
    finished=finish_body(raw,midtone_gamma=1,saturation=1,sharp_amount=1.2)
    assert np.array_equal(np.asarray(raw)[:,:,3],np.asarray(finished)[:,:,3])
    finished.save(ART/'lamellar_rack_native_finished.png')
    strip=Image.new('RGB',(1000,390),rack.BG[:3])
    samples=[('R1: short / soft',HERE/'review/rack_r1/lamellar_rack_native.png'),
             ('R2: longer / sharp',ART/'lamellar_rack_native_finished.png')]
    for k,(label,file) in enumerate(samples):
        im=Image.open(file).convert('RGBA')
        strip.paste(rack.panel(im,5),(k*500+90,42))
        strip.paste(rack.panel(im,1),(k*500+12,165))
        ImageDraw.Draw(strip).text((k*500+15,12),label+' | 1x and 5x',font=rack.FONT,fill='white')
    strip.save(ART/'clarity_length_before_after.png')
    return finished

def main():
    prop=finish_prop()
    basefile=OLD/'native_rack_clean_plate.png';basehash=hashlib.sha256(basefile.read_bytes()).hexdigest()
    base=Image.open(basefile).convert('RGBA')
    rack.ART=ART;frames=[];checks=[]
    for n in range(1,17):
        out=rack.composed(n,base,prop)
        b=out.getbbox();assert b and b[0]>0 and b[1]>0 and b[2]<rack.W and b[3]<rack.H
        path=OUT/f'lamellar_rack_stage_{n:02}.png';out.save(path)
        frame=Image.new('RGB',(rack.W*8,rack.H*4+80),rack.BG[:3]);d=ImageDraw.Draw(frame)
        d.text((16,10),'Previous rack: chest only',font=rack.FONT,fill='white')
        d.text((rack.W*4+16,10),'Revised: original skirt + sharper plates',font=rack.FONT,fill='white')
        d.text((16,37),f'Stock appearance {n:02}/16 | same rack, spacing and shoulder pieces',font=rack.SMALL,fill='#dedbc7')
        previous=Image.open(OLD/f'lamellar_rack_stage_{n:02}.png').convert('RGBA')
        frame.paste(rack.panel(previous),(0,65));frame.paste(rack.panel(out),(rack.W*4,65));frames.append(frame)
        checks.append({'appearance':n,'native_target':f'anim_goods {128+n:03}','alpha_bounds':b,
                       'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'garments':n})
    pal_source=Image.new('RGB',(frames[0].width*2,frames[0].height*2),rack.BG[:3])
    for k,i in enumerate([0,7,8,15]):pal_source.paste(frames[i],((k%2)*frames[i].width,(k//2)*frames[i].height))
    pal=pal_source.quantize(colors=256)
    indexed=[im.quantize(palette=pal,dither=Image.Dither.NONE) for im in frames]
    gif=OUT/'rack_fill_before_after.gif'
    indexed[0].save(gif,save_all=True,append_images=indexed[1:],duration=[850]+[450]*14+[1400],loop=0,disposal=2,optimize=False)
    frames[15].save(OUT/'full_rack_before_after.png')
    frames[0].save(OUT/'single_rack_before_after.png')
    contact=Image.new('RGB',(rack.W*12,rack.H*12+120),rack.BG[:3])
    for k in range(16):
        x=(k%4)*rack.W*3;y=(k//4)*(rack.H*3+30)
        im=Image.open(OUT/f'lamellar_rack_stage_{k+1:02}.png').convert('RGBA')
        contact.paste(rack.panel(im,3),(x,y+24));ImageDraw.Draw(contact).text((x+10,y+2),f'Stock appearance {k+1:02}',font=rack.SMALL,fill='white')
    contact.save(OUT/'all_16_stages.png')
    native=Image.new('RGB',(rack.W*3,rack.H+35),rack.BG[:3])
    for j,n in enumerate([1,8,16]):
        im=Image.open(OUT/f'lamellar_rack_stage_{n:02}.png').convert('RGBA');native.paste(rack.panel(im,1),(j*rack.W,28))
        ImageDraw.Draw(native).text((j*rack.W+5,5),f'Appearance {n:02} | 1x',font=rack.SMALL,fill='white')
    native.save(OUT/'native_size_strip.png')
    assert hashlib.sha256(basefile.read_bytes()).hexdigest()==basehash
    assert len({r['sha256'] for r in checks})==16
    with Image.open(gif) as im:
        assert im.n_frames==16;duration=0
        for i in range(16):im.seek(i);im.load();duration+=im.info['duration']
    assert duration==8550 and gif.stat().st_size<5*1024*1024
    a=np.asarray(prop);opaque=a[:,:,3]>200;old=Image.open(HERE/'review/rack_r1/lamellar_rack_native.png')
    report={'status':'Rack R2 visual review pending','base_sha256_unchanged':basehash,
            'layout_centers_unchanged':rack.CENTERS,'stages':checks,'gif_frames':16,'gif_ms':duration,'gif_bytes':gif.stat().st_size,
            'sampling_fix':'Cycles Gaussian filter_width 1.5 to 0.45; scene.render.filter_size did not control Cycles width',
            'finishing':'Existing finish_body, gamma 1, saturation 1, sharp amount 1.2; interior luma delta limited to 8/255; alpha unchanged',
            'prop_alpha_bounds_before_after':[old.getbbox(),prop.getbbox()],
            'near_white_pixels_all_rgb_250':int(np.all(a[:,:,:3][opaque]>=250,axis=1).sum()),
            'native_wood_and_platform':'Identical repaired R1 base',
            'installation':False}
    (HERE/'rack_r2_validation.json').write_text(json.dumps(report,indent=2))
    (OUT/'index.html').write_text('''<!doctype html><meta charset="utf-8"><title>Lamellar rack — longer and clearer</title><style>body{background:#292c28;color:#eee;font:17px system-ui;max-width:1220px;margin:28px auto;padding:0 22px}img{max-width:100%;height:auto;image-rendering:pixelated}p{line-height:1.5;max-width:980px}</style><h1>Lamellar rack — longer and clearer</h1><p>The original skirt is restored. The renderer's smoothing filter is corrected and the plates receive a small interior sharpening pass. Rack layout, shoulder pieces and steel finish stay the same.</p><h2>Rack filling — before and after</h2><p>The GIF steps through stock appearances; it is not a motion animation.</p><img src="rack_fill_before_after.gif"><h2>Full rack</h2><img src="full_rack_before_after.png"><h2>One garment</h2><img src="single_rack_before_after.png"><img src="../../review/rack_r2/clarity_length_before_after.png"><h2>Original skirt detail</h2><img style="image-rendering:auto" src="../../review/rack_r2/lamellar_skirt_detail.png"><p>Local review candidate, not installed. The previously approved carry preview is unchanged. Viking lamellar armor by nordwar, CC BY 4.0.</p>''',encoding='utf-8')
    print('Rack R2 verified:',len(checks),'stages;',gif.stat().st_size,'GIF bytes')

if __name__=='__main__':main()
