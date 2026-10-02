"""Composite verified Blender renders for review; never edit the rendered anatomy."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).resolve().parents[2]/'review/low_jab_r45'
BG=(43,46,50,255);FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19)
SAMPLES=list(range(1,50,2))

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def tile(path,label):
    with Image.open(path) as im:
        im=im.convert('RGBA');out=Image.new('RGBA',(im.width,im.height+36),BG);out.alpha_composite(im)
    ImageDraw.Draw(out).text((10,out.height-30),label,font=FONT,fill='white')
    return out.convert('RGB')

def main():
    r=json.loads((OUT/'build_receipt.json').read_text(encoding='utf-8'))
    c=json.loads((OUT/'saved_checks.json').read_text(encoding='utf-8'))
    assert r['candidate_sha256']==c['candidate_sha256'];assert len(c['samples'])==97
    media={};images={}
    # 24 intervals at 24 fps, sampled every other frame = 2 s. The closing duplicate
    # is used in the key sheet but not added as an extra pause to the loop.
    durations=[80 if i%3!=2 else 90 for i in range(24)]
    assert sum(durations)==2000
    for view in ('side','threequarter','full_horse'):
        frames=[tile(OUT/'frames'/view/f'{f:02d}.png',f'Second jab / {view.replace("_"," ")} / frame {f:02d} / R45') for f in SAMPLES]
        images[view]=frames
        dest=OUT/f'border_rider_second_jab_{view}_r45.gif'
        frames[0].save(dest,save_all=True,append_images=frames[1:-1],duration=durations,loop=0,optimize=False,disposal=2)
        with Image.open(dest) as gif:
            assert gif.n_frames==24
            total=0
            for i in range(gif.n_frames):gif.seek(i);total+=gif.info['duration']
            assert total==2000
        media[dest.name]={'sha256':sha(dest),'frames':24,'cycle_ms':total}
        contact=Image.new('RGB',(5*320,5*338),BG[:3])
        for i,im in enumerate(frames):
            contact.paste(im.resize((320,338),Image.Resampling.LANCZOS),((i%5)*320,(i//5)*338))
        contact.save(OUT/f'all_second_jab_phases_{view}_r45.jpg',quality=94)
    paired=[]
    for a,b in zip(images['side'][:-1],images['threequarter'][:-1]):
        f=Image.new('RGB',(960,507),BG[:3]);f.paste(a.resize((480,507),Image.Resampling.LANCZOS),(0,0))
        f.paste(b.resize((480,507),Image.Resampling.LANCZOS),(480,0));paired.append(f)
    dest=OUT/'border_rider_second_jab_two_views_r45.gif'
    paired[0].save(dest,save_all=True,append_images=paired[1:],duration=durations,loop=0,optimize=False,disposal=2)
    media[dest.name]={'sha256':sha(dest),'frames':24,'cycle_ms':2000}
    sheet=Image.new('RGB',(3*640,3*676),BG[:3])
    for row,view in enumerate(('side','threequarter','full_horse')):
        for col,f in enumerate((7,17,33)):
            label={7:'draw back',17:'reach',33:'recover'}[f]
            sheet.paste(tile(OUT/'frames'/view/f'{f:02d}.png',f'{view.replace("_"," ")} / {label}'),(col*640,row*676))
    sheet.save(OUT/'second_jab_key_poses_r45.jpg',quality=94)
    sheet=Image.new('RGB',(3*640,2*676),BG[:3])
    for col,view in enumerate(('front','back','side_unobstructed')):
        for row,f in enumerate((7,17)):
            sheet.paste(tile(OUT/'keys'/view/f'{f:02d}.png',f'{view.replace("_"," ")} / {"draw back" if f==7 else "reach"}'),(col*640,row*676))
    sheet.save(OUT/'second_jab_extra_angles_r45.jpg',quality=94)
    for p in OUT.glob('*.gif'):assert p.stat().st_size<8_000_000,(p,p.stat().st_size)
    (OUT/'media_receipt.json').write_text(json.dumps({'candidate_sha256':r['candidate_sha256'],'media':media,
        'composer_sha256':sha(Path(__file__)),'source':'Actual headless Blender 4.4 Cycles renders',
        'author_review':'pending','installed':False},indent=2),encoding='utf-8')
    print('R45 review media composed: 2-second full recovery loop, 3 views and key-pose sheets.')

if __name__=='__main__':main()
