"""R4: pass native pegs through far-row armholes; keep accepted row exact."""
from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw,ImageChops
import preview_rack_r1 as rack
import preview_rack_r3 as r3

HERE=Path(__file__).resolve().parent
ART=HERE/'review/rack_r4';OUT=HERE/'_native/rack_r4'
PREVIOUS=HERE/'_native/rack_r3'

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    base,prop,_=r3.load_inputs()
    hidden=ImageChops.subtract(Image.open(ART/'calibrated_full.png').getchannel('A'),
                               Image.open(ART/'calibrated_visible.png').getchannel('A'))
    inputs=[r3.BASEFILE,r3.PROPFILE,HERE/'local_blends/medium_rack_r2.blend',
            HERE/'local_blends/medium_carry_r3.blend',
            HERE.parent/'varangian/gear/_source/prepared/varangian_armour.blend']
    inputs += [HERE/f'_native/rack_r{r}/lamellar_rack_stage_{n:02}.png' for r in [2,3] for n in range(1,17)]
    protected={str(p.relative_to(HERE.parent.parent)):r3.sha(p) for p in inputs}
    frames=[];checks=[]
    def compose(n,show_near=True):return r3.composed(n,base,prop,hidden,shift=(0,0),show_near=show_near)
    for n in range(1,17):
        previous=Image.open(PREVIOUS/f'lamellar_rack_stage_{n:02}.png').convert('RGBA')
        revised=compose(n);difference=np.any(np.asarray(previous)!=np.asarray(revised),axis=2)
        changed=int(difference.sum());assert changed==0 if n<=8 else changed>0
        r2=Image.open(HERE/f'_native/rack_r2/lamellar_rack_stage_{n:02}.png').convert('RGBA')
        if n<=8:assert np.array_equal(np.asarray(revised),np.asarray(r2))
        allowed=Image.new('L',base.size)
        for i in range(8,n):
            x,y=rack.CENTERS[i]
            for dy in [0,5]:
                mask=Image.new('L',base.size);mask.paste(prop.getchannel('A'),(x-32,y+dy-32))
                allowed=ImageChops.lighter(allowed,mask)
        assert not np.any(difference & (np.asarray(allowed)==0))
        bounds=revised.getbbox();assert bounds[0]>0 and bounds[1]>0 and bounds[2]<rack.W and bounds[3]<rack.H
        path=OUT/f'lamellar_rack_stage_{n:02}.png';revised.save(path);rack.original(n)
        frame=Image.new('RGB',(rack.W*8,rack.H*4+80),rack.BG[:3]);d=ImageDraw.Draw(frame)
        d.text((16,10),'Rejected R3: posts above the armor',font=rack.FONT,fill='white')
        d.text((rack.W*4+16,10),'R4: posts pass through the armor',font=rack.FONT,fill='white')
        d.text((16,37),f'Stock appearance {n:02}/16 | '+('First section unchanged' if n<=8 else 'Far end revised; review pending'),font=rack.SMALL,fill='#dedbc7')
        frame.paste(rack.panel(previous),(0,65));frame.paste(rack.panel(revised),(rack.W*4,65));frames.append(frame)
        checks.append({'appearance':n,'changed_pixels_from_R3':changed,'alpha_bounds':bounds,'sha256':r3.sha(path)})
    pal_source=Image.new('RGB',(frames[0].width*2,frames[0].height*2),rack.BG[:3])
    for k,i in enumerate([0,7,8,15]):pal_source.paste(frames[i],((k%2)*frames[i].width,(k//2)*frames[i].height))
    pal=pal_source.quantize(colors=256);indexed=[f.quantize(palette=pal,dither=Image.Dither.NONE) for f in frames]
    gif=OUT/'rack_fill_before_after.gif';durations=[350]*7+[900]+[600]*7+[1600]
    indexed[0].save(gif,save_all=True,append_images=indexed[1:],duration=durations,loop=0,disposal=2,optimize=False)
    frames[15].save(OUT/'full_rack_before_after.png');frames[8].save(OUT/'far_row_start_before_after.png')
    # Complaint-focused proof uses the actual native first peg, not a new rod.
    _,_,old_hidden=r3.load_inputs()
    before=r3.composed(9,base,prop,old_hidden,show_near=False)
    after=compose(9,False)
    crop=(24,6,55,56);close=Image.new('RGB',(744,660),rack.BG[:3]);d=ImageDraw.Draw(close)
    for j,(label,im) in enumerate([('R3: above the garment',before),('R4: through the armhole',after)]):
        close.paste(rack.panel(im.crop(crop),12),(j*372,60));d.text((j*372+10,10),label,font=rack.FONT,fill='white')
    d.text((12,35),'Actual native post; front garments hidden for inspection',font=rack.SMALL,fill='#dedbc7')
    close.save(OUT/'post_through_armor_closeup.png')
    diagnostic=Image.new('RGB',(rack.W*8,rack.H*4+80),rack.BG[:3]);d=ImageDraw.Draw(diagnostic)
    for j,(label,im) in enumerate([('Rejected R3',r3.composed(16,base,prop,old_hidden,show_near=False)),('R4: peg passes inside the armor',compose(16,False))]):
        diagnostic.paste(rack.panel(im),(j*rack.W*4,65));d.text((j*rack.W*4+16,10),label,font=rack.FONT,fill='white')
    d.text((16,37),'Attachment inspection: foreground garments hidden only in this view',font=rack.SMALL,fill='#dedbc7')
    diagnostic.save(OUT/'far_row_attachment_inspection.png')
    sheet=Image.new('RGB',(rack.W*12,(rack.H*3+30)*4),rack.BG[:3]);d=ImageDraw.Draw(sheet)
    for k in range(16):
        x=(k%4)*rack.W*3;y=(k//4)*(rack.H*3+30)
        sheet.paste(rack.panel(compose(k+1),3),(x,y+26))
        d.text((x+10,y+4),f'Stock {k+1:02} | '+('unchanged' if k<8 else 'R4 far end'),font=rack.SMALL,fill='white')
    sheet.save(OUT/'all_16_stages.png')
    native=Image.new('RGB',(rack.W*3,rack.H+35),rack.BG[:3]);d=ImageDraw.Draw(native)
    for j,n in enumerate([8,9,16]):native.paste(rack.panel(compose(n),1),(j*rack.W,30));d.text((j*rack.W+5,5),f'Stock {n:02} | 1x',font=rack.SMALL,fill='white')
    native.save(OUT/'native_size_strip.png')
    # Check the entire central cross-section of every far peg; R3's narrow
    # mask left a strip of native wood drawn over the opaque chest surface.
    unmasked=r3.composed(16,base,prop,hidden,shift=(0,0),occlude=False)
    final=compose(16);contact=[]
    for x,y in rack.CENTERS[8:]:
        # The native center section has four solid pixels. A fifth row below
        # is transparent (or 4/255 alpha), so it cannot be an opaque-wood test.
        points=[(x,y+dy) for dy in [-4,-3,-2,-1]]
        assert all(base.getpixel(pt)[3]>220 for pt in points)
        assert all(hidden.getpixel((32,32+dy))==255 for dy in [-4,-3,-2,-1])
        changed=sum(final.getpixel(pt)!=unmasked.getpixel(pt) for pt in points)
        assert changed==4
        contact.append({'garment_origin':[x,y],'central_peg_cross_section_pixels_hidden':changed})
    assert all(r3.sha(HERE.parent.parent/p)==h for p,h in protected.items())
    with Image.open(gif) as im:
        assert im.n_frames==16;ms=0
        for i in range(16):im.seek(i);im.load();ms+=im.info['duration']
    assert ms==sum(durations) and gif.stat().st_size<5*1024*1024
    assert len({s['sha256'] for s in checks})==16
    report={'status':'R3 mounting rejected; R4 mounting awaits author review; R2 garment appearance retained',
            'far_shift_relative_R2':[0,0],'far_shift_relative_R3':[0,-5],
            'first_eight_pixel_identical_R2_R3':True,'all_changes_within_far_garment_silhouettes':True,
            'peg_cross_sections':contact,'stages':checks,'protected_inputs_sha256_unchanged':protected,
            'gif_frames':16,'gif_ms':ms,'gif_bytes':gif.stat().st_size,'installed':False,
            'limits':'Native rack composite with calibrated model-derived peg visibility, not a full 3D rack or in-game check; ground shadow unchanged.'}
    (HERE/'rack_r4_validation.json').write_text(json.dumps(report,indent=2))
    (OUT/'index.html').write_text('''<!doctype html><meta charset="utf-8"><title>Rack — posts through armor</title><style>body{background:#292c28;color:#eee;font:17px system-ui;max-width:1220px;margin:28px auto;padding:0 22px}img{max-width:100%;height:auto;image-rendering:pixelated}p{line-height:1.5}</style><h1>Posts through the armor</h1><p>The far garments return to their earlier height. Each wooden peg passes through the arm openings and is hidden by the armor shell. The first eight stock stages and the approved armor appearance are unchanged.</p><h2>Attachment close-up</h2><img src="post_through_armor_closeup.png"><h2>Full rack</h2><img src="full_rack_before_after.png"><h2>All stock stages</h2><img src="rack_fill_before_after.gif"><h2>Far row exposed for inspection</h2><img src="far_row_attachment_inspection.png"><h2>Native size</h2><img src="native_size_strip.png"><p>R4 mounting awaits review; not installed. Original Viking lamellar armor by nordwar, CC BY 4.0.</p>''',encoding='utf-8')
    print(json.dumps({'stages':16,'first_eight_unchanged':True,'peg_cross_sections_checked':len(contact),'gif_bytes':gif.stat().st_size}))

if __name__=='__main__':main()
