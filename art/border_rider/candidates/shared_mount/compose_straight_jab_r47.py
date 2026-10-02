"""Package actual R47 Cycles frames and matched R46 direction comparisons."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).resolve().parents[2]/'review/straight_jab_r47';OLD=OUT.parent/'body_jab_r46'
BG=(43,46,50,255);FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19)
SAMPLES=list(range(1,50,2));DURATIONS=[80 if i%3!=2 else 90 for i in range(24)]

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tile(path,label):
    with Image.open(path) as im:
        im=im.convert('RGBA');out=Image.new('RGBA',(im.width,im.height+36),BG);out.alpha_composite(im)
    ImageDraw.Draw(out).text((10,out.height-30),label,font=FONT,fill='white')
    return out.convert('RGB')

def main():
    receipt=json.loads((OUT/'build_receipt.json').read_text(encoding='utf-8'))
    checks=json.loads((OUT/'saved_checks.json').read_text(encoding='utf-8'))
    assert receipt['candidate_sha256']==checks['candidate_sha256']
    assert len(checks['checks']['samples'])==len(checks['direction_checks']['samples'])==97
    media={};images={}
    for view in ('side','threequarter','full_horse'):
        frames=[tile(OUT/'frames'/view/f'{f:02d}.png',f'Straight low jab / {view.replace("_"," ")} / frame {f:02d} / R47') for f in SAMPLES]
        images[view]=frames;dest=OUT/f'border_rider_straight_jab_{view}_r47.gif'
        frames[0].save(dest,save_all=True,append_images=frames[1:-1],duration=DURATIONS,loop=0,optimize=False,disposal=2)
        with Image.open(dest) as gif:
            assert gif.n_frames==24;total=0
            for i in range(gif.n_frames):gif.seek(i);total+=gif.info['duration']
            assert total==2000
        media[dest.name]={'sha256':sha(dest),'frames':24,'cycle_ms':total}
        contact=Image.new('RGB',(5*320,5*338),BG[:3])
        for i,im in enumerate(frames):contact.paste(im.resize((320,338),Image.Resampling.LANCZOS),((i%5)*320,(i//5)*338))
        contact.save(OUT/f'all_straight_jab_phases_{view}_r47.jpg',quality=94)
    paired=[]
    for a,b in zip(images['side'][:-1],images['threequarter'][:-1]):
        im=Image.new('RGB',(960,507),BG[:3]);im.paste(a.resize((480,507),Image.Resampling.LANCZOS),(0,0))
        im.paste(b.resize((480,507),Image.Resampling.LANCZOS),(480,0));paired.append(im)
    dest=OUT/'border_rider_straight_jab_two_views_r47.gif'
    paired[0].save(dest,save_all=True,append_images=paired[1:],duration=DURATIONS,loop=0,optimize=False,disposal=2)
    media[dest.name]={'sha256':sha(dest),'frames':24,'cycle_ms':2000}
    # R46 and R47 use these same close cameras, frame labels and native lighting.
    comparison=Image.new('RGB',(4*640,2*676),BG[:3])
    for row,f in enumerate((7,17)):
        for col,(view,root,round_) in enumerate([('front',OLD,'R46 before'),('front',OUT,'R47 review'),
                                               ('side_unobstructed',OLD,'R46 before'),('side_unobstructed',OUT,'R47 review')]):
            comparison.paste(tile(root/'keys'/view/f'{f:02d}.png',f'{round_} / {view.replace("_"," ")} / frame {f}'),(col*640,row*676))
    comparison.save(OUT/'straight_jab_before_after_r47.jpg',quality=94)
    extra=Image.new('RGB',(3*640,2*676),BG[:3])
    for col,view in enumerate(('front','back','side_unobstructed')):
        for row,f in enumerate((7,17)):
            extra.paste(tile(OUT/'keys'/view/f'{f:02d}.png',f'{view.replace("_"," ")} / {"wind-up" if f==7 else "reach"}'),(col*640,row*676))
    extra.save(OUT/'straight_jab_extra_angles_r47.jpg',quality=94)
    for p in OUT.glob('*.gif'):assert p.stat().st_size<5_000_000,(p,p.stat().st_size)
    (OUT/'media_receipt.json').write_text(json.dumps({'candidate_sha256':receipt['candidate_sha256'],
        'composer_sha256':sha(Path(__file__)),'media':media,'source':'Headless Blender 4.4 Cycles renders',
        'comparison_source_scene_sha256':receipt['source_sha256'],'author_review':'pending','installed':False},indent=2),encoding='utf-8')
    print('R47 body-jab review and matched direction comparison composed.')

if __name__=='__main__':main()
