"""Far-row mounting correction; preserve the approved R2 garment and first row."""
from pathlib import Path
import hashlib,json
import numpy as np
from PIL import Image,ImageDraw,ImageChops
import preview_rack_r1 as rack

HERE=Path(__file__).resolve().parent
ART=HERE/'review/rack_r3'
OUT=HERE/'_native/rack_r3'
PREVIOUS=HERE/'_native/rack_r2'
BASEFILE=HERE/'_native/rack_r1/native_rack_clean_plate.png'
PROPFILE=HERE/'review/rack_r2/lamellar_rack_native_finished.png'
FAR_SHIFT=(0,5)
APPROVED_CENTERS=list(rack.CENTERS)

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def load_inputs():
    rack.ART=HERE/'review/rack_r2'
    base=Image.open(BASEFILE).convert('RGBA')
    prop=Image.open(PROPFILE).convert('RGBA')
    visible=Image.open(ART/'peg_visible.png').getchannel('A')
    full=Image.open(ART/'peg_unoccluded.png').getchannel('A')
    return base,prop,ImageChops.subtract(full,visible)

def composed(count,base,prop,hidden_peg,shift=FAR_SHIFT,occlude=True,show_near=True):
    floor=rack.polygon([(12,63),(25,51),(114,91),(94,105)],base.size)
    floor=floor.transform(base.size,Image.Transform.AFFINE,(1,0,-rack.BASE[0],0,1,-rack.BASE[1]))
    a=np.array(base);native_shadow=(a[:,:,:3].max(2)<=5)&(a[:,:,3]<220)
    a[native_shadow]=0;a[:,:,3][np.asarray(floor)>0]=0;wood=Image.fromarray(a)
    # Ground and shadow use the unchanged R2 coordinates. The correction seats
    # only the far garments lower on the existing rack, not a new floor/rack.
    shade=rack.shadow_layer(count)
    shade.putalpha(ImageChops.multiply(shade.getchannel('A'),floor))
    ground=base.copy();ground.alpha_composite(shade);ground.alpha_composite(wood)
    far=Image.new('RGBA',base.size);hidden=Image.new('L',base.size)
    centers=[]
    for i in range(8,min(count,16)):
        x,y=APPROVED_CENTERS[i];x+=shift[0];y+=shift[1];centers.append((x,y))
        far.alpha_composite(prop,(x-32,y-32))
        mask=Image.new('L',base.size);mask.paste(hidden_peg,(x-32,y-32))
        hidden=ImageChops.lighter(hidden,mask)
    if occlude:
        # The main longitudinal spine is in front of the far row, regardless
        # of which parts of an individual transverse peg are hidden by armor.
        spine=rack.polygon([(17,7),(21,7),(112,52),(112,58),(18,13)],base.size)
        spine=spine.transform(base.size,Image.Transform.AFFINE,(1,0,-rack.BASE[0],0,1,-rack.BASE[1]))
        hidden=ImageChops.subtract(hidden,spine)
        wood.putalpha(ImageChops.multiply(wood.getchannel('A'),ImageChops.invert(hidden)))
    ground.alpha_composite(far);ground.alpha_composite(wood)
    if show_near:
        for i in range(min(count,8)):
            x,y=APPROVED_CENTERS[i];ground.alpha_composite(prop,(x-32,y-32))
    return ground

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    inputs=[BASEFILE,PROPFILE,HERE/'local_blends/medium_rack_r2.blend',
            HERE/'local_blends/medium_carry_r3.blend',
            HERE.parent/'varangian/gear/_source/prepared/varangian_armour.blend']
    inputs += [PREVIOUS/f'lamellar_rack_stage_{n:02}.png' for n in range(1,17)]
    protected={str(p.relative_to(HERE.parent.parent)):sha(p) for p in inputs}
    base,prop,hidden=load_inputs();frames=[];checks=[]
    for n in range(1,17):
        previous=Image.open(PREVIOUS/f'lamellar_rack_stage_{n:02}.png').convert('RGBA')
        revised=composed(n,base,prop,hidden)
        changed=np.any(np.asarray(previous)!=np.asarray(revised),axis=2)
        changed_count=int(changed.sum())
        assert changed_count==0 if n<=8 else changed_count>0
        bounds=revised.getbbox()
        assert bounds and bounds[0]>0 and bounds[1]>0 and bounds[2]<rack.W and bounds[3]<rack.H
        path=OUT/f'lamellar_rack_stage_{n:02}.png';revised.save(path)
        # All altered pixels must lie within old/new far garment silhouettes.
        allowed=Image.new('L',base.size)
        for i in range(8,n):
            x,y=APPROVED_CENTERS[i]
            for dy in [0,FAR_SHIFT[1]]:
                mask=Image.new('L',base.size);mask.paste(prop.getchannel('A'),(x-32,y+dy-32))
                allowed=ImageChops.lighter(allowed,mask)
        assert not np.any(changed & (np.asarray(allowed)==0))
        # original() also verifies every relevant native sprite's recorded hash.
        rack.original(n)
        frame=Image.new('RGB',(rack.W*8,rack.H*4+80),rack.BG[:3]);d=ImageDraw.Draw(frame)
        d.text((16,10),'Before: R2 mounting',font=rack.FONT,fill='white')
        d.text((rack.W*4+16,10),'R3: far row seated on the pegs',font=rack.FONT,fill='white')
        desc='First section preserved exactly' if n<=8 else 'Far end corrected — awaiting your review'
        d.text((16,37),f'Stock appearance {n:02}/16 | {desc}',font=rack.SMALL,fill='#dedbc7')
        frame.paste(rack.panel(previous),(0,65));frame.paste(rack.panel(revised),(rack.W*4,65));frames.append(frame)
        checks.append({'appearance':n,'native_target':f'anim_goods {128+n:03}',
                       'changed_pixels':changed_count,'alpha_bounds':bounds,'sha256':sha(path)})
    palette_source=Image.new('RGB',(frames[0].width*2,frames[0].height*2),rack.BG[:3])
    for k,i in enumerate([0,7,8,15]):palette_source.paste(frames[i],((k%2)*frames[i].width,(k//2)*frames[i].height))
    pal=palette_source.quantize(colors=256)
    indexed=[f.quantize(palette=pal,dither=Image.Dither.NONE) for f in frames]
    gif=OUT/'rack_fill_before_after.gif'
    durations=[350]*7+[900]+[600]*7+[1600]
    indexed[0].save(gif,save_all=True,append_images=indexed[1:],duration=durations,loop=0,disposal=2,optimize=False)
    frames[15].save(OUT/'full_rack_before_after.png');frames[8].save(OUT/'far_row_start_before_after.png')
    sheet=Image.new('RGB',(rack.W*12,(rack.H*3+30)*4),rack.BG[:3]);d=ImageDraw.Draw(sheet)
    for k in range(16):
        x=(k%4)*rack.W*3;y=(k//4)*(rack.H*3+30)
        im=Image.open(OUT/f'lamellar_rack_stage_{k+1:02}.png').convert('RGBA')
        sheet.paste(rack.panel(im,3),(x,y+26))
        d.text((x+10,y+4),f'Stock {k+1:02} | '+('unchanged' if k<8 else 'far end corrected'),font=rack.SMALL,fill='white')
    sheet.save(OUT/'all_16_stages.png')
    diagnostic=Image.new('RGB',(rack.W*8,rack.H*4+80),rack.BG[:3]);d=ImageDraw.Draw(diagnostic)
    for j,(label,shift,occ) in enumerate([('Before: R2 far row',(0,0),False),('R3: seated on the native pegs',FAR_SHIFT,True)]):
        im=composed(16,base,prop,hidden,shift,occ,show_near=False)
        diagnostic.paste(rack.panel(im),(j*rack.W*4,65));d.text((j*rack.W*4+16,10),label,font=rack.FONT,fill='white')
    d.text((16,37),'Attachment inspection: foreground garments hidden in this view only',font=rack.SMALL,fill='#dedbc7')
    diagnostic.save(OUT/'far_row_attachment_inspection.png')
    native=Image.new('RGB',(rack.W*3,rack.H+35),rack.BG[:3]);d=ImageDraw.Draw(native)
    for j,n in enumerate([8,9,16]):
        im=Image.open(OUT/f'lamellar_rack_stage_{n:02}.png').convert('RGBA')
        native.paste(rack.panel(im,1),(j*rack.W,30));d.text((j*rack.W+5,5),f'Stock {n:02} | 1x',font=rack.SMALL,fill='white')
    native.save(OUT/'native_size_strip.png')
    assert all(sha(HERE.parent.parent/p)==h for p,h in protected.items())
    with Image.open(gif) as im:
        assert im.n_frames==16;decoded_ms=0
        for i in range(16):im.seek(i);im.load();decoded_ms+=im.info['duration']
    assert decoded_ms==sum(durations) and gif.stat().st_size<5*1024*1024
    assert len({s['sha256'] for s in checks})==16
    report={'status':'R2 garment look approved; far-row R3 mounting awaits author review',
            'far_shift_native_pixels':FAR_SHIFT,'first_eight_pixel_identical':True,
            'all_changes_within_far_garment_silhouettes':True,
            'protected_inputs_sha256_unchanged':protected,'stages':checks,
            'gif_frames':16,'gif_ms':decoded_ms,'gif_bytes':gif.stat().st_size,
            'geometry_material_render_changes':False,'installed':False,
            'limits':'2D rack fit with model-derived peg visibility; unchanged approximate platform shadows; not an in-game check or inventory quantity mapping.'}
    (HERE/'rack_r3_validation.json').write_text(json.dumps(report,indent=2))
    (OUT/'index.html').write_text('''<!doctype html><meta charset="utf-8"><title>Lamellar rack — far-end mounting</title><style>body{background:#292c28;color:#eee;font:17px system-ui;max-width:1220px;margin:28px auto;padding:0 22px}img{max-width:100%;height:auto;image-rendering:pixelated}p{line-height:1.5;max-width:980px}</style><h1>Far-end rack mounting</h1><p>The approved long, clear armor stays the same. Only the far row is seated lower on the native wooden pegs, with their overlap corrected. The first eight stock appearances are pixel-identical to R2.</p><h2>Full rack — before and after</h2><img src="full_rack_before_after.png"><h2>Rack filling</h2><p>All 16 stock appearances; the correction begins at stage 9. Far-end approval is still pending.</p><img src="rack_fill_before_after.gif"><h2>Far row with the foreground garments hidden</h2><img src="far_row_attachment_inspection.png"><h2>First far-side garment</h2><img src="far_row_start_before_after.png"><h2>Actual pixel size</h2><img src="native_size_strip.png"><p>Local review; not installed or checked in-game. Viking lamellar armor by nordwar, CC BY 4.0.</p>''',encoding='utf-8')
    print(json.dumps({'stages':16,'first_eight_pixel_identical':True,'changed_pixels_9_to_16':[s['changed_pixels'] for s in checks[8:]],'gif_bytes':gif.stat().st_size}))

if __name__=='__main__':main()
