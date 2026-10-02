"""Package real Cycles renders; no repainting or generated replacement art."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/barding_r2'
BG=(43,45,49);FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
LABEL={3:'Front',2:'Front right',1:'Right',0:'Rear right',7:'Rear',6:'Rear left',5:'Left',4:'Front left'}
def image(name,size=640):
    with Image.open(OUT/'frames'/f'{name}.png') as src:
        im=src.convert('RGBA');box=im.getchannel('A').getbbox();assert box,name
        if not name.startswith('head_'):assert min(box[0],box[1])>0 and max(box[2],box[3])<640,(name,box)
        bg=Image.new('RGBA',im.size,BG+(255,));bg.alpha_composite(im)
        return bg.convert('RGB').resize((size,size),Image.Resampling.LANCZOS)
def tile(name,label,size=640):
    out=Image.new('RGB',(size,size+34),BG);out.paste(image(name,size));ImageDraw.Draw(out).text((12,size+4),label,font=FONT,fill='white');return out
def main():
    frames=[tile(f'{state}_f{f}',f'{state.title()} — {LABEL[f]}',512) for f in (3,5,4) for state in ('before','after')]
    compare=Image.new('RGB',(1024,3*546),BG)
    for k,im in enumerate(frames):compare.paste(im,((k%2)*512,(k//2)*546))
    compare.save(OUT/'cataphract_barding_before_after_r2.jpg',quality=94)
    proof=Image.new('RGB',(1280,674),BG)
    for k,state in enumerate(('before','after')):proof.paste(tile(f'{state}_f4',state.title()),(k*640,0))
    proof.save(OUT/'cataphract_barding_comparison_r2.jpg',quality=95)
    manifest=json.loads((R/'art/cataphract/review/rest_idle_r1/manifest.json').read_text())
    native=int(round(manifest['cameras']['4']['ortho']*57.37))
    strip=Image.new('RGB',(2*(native*5+48),native*4+60),BG)
    for k,state in enumerate(('before','after')):
        im=image(f'{state}_f4',native);x=k*(native*5+48)
        strip.paste(im,(x+8,30));strip.paste(im.resize((native*4,native*4),Image.Resampling.NEAREST),(x+native+24,30))
        ImageDraw.Draw(strip).text((x+10,4),f'{state.title()} — 1x / 4x',font=FONT,fill='white')
    strip.save(OUT/'cataphract_barding_native_r2.png')
    head=Image.new('RGB',(1920,674),BG)
    for k,f in enumerate((3,5,4)):head.paste(tile(f'head_after_f{f}',LABEL[f]),(k*640,0))
    head.save(OUT/'cataphract_head_armor_r2.jpg',quality=94)
    if (OUT/'frames/after_f7.png').is_file():
        sheet=Image.new('RGB',(4*480,2*514),BG)
        for k,f in enumerate((3,2,1,0,7,6,5,4)):sheet.paste(tile(f'after_f{f}',LABEL[f],480),((k%4)*480,(k//4)*514))
        sheet.save(OUT/'cataphract_barding_all_angles_r2.jpg',quality=94)
    if (OUT/'frames/idle_12_f4.png').is_file():
        motion=Image.new('RGB',(4*400,434),BG)
        for k,p in enumerate((1,4,7,10)):motion.paste(tile(f'idle_{p:02d}_f4',f'Idle phase {p}',400),(k*400,0))
        motion.save(OUT/'cataphract_barding_idle_keys_r2.jpg',quality=94)
        for f in (5,4):
            imgs=[tile(f'idle_{p:02d}_f{f}',f'Connected barding — {LABEL[f]}') for p in range(1,13)]
            gif=OUT/f'cataphract_barding_idle_f{f}_r2.gif'
            imgs[0].save(gif,save_all=True,append_images=imgs[1:],duration=150,loop=0,optimize=False,disposal=2)
            with Image.open(gif) as src:
                assert src.n_frames==12
                total=0
                for j in range(src.n_frames):src.seek(j);total+=src.info['duration']
                assert total==1800
    receipt={'outputs':{p.name:{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in OUT.glob('*') if p.suffix in ('.jpg','.gif','.png')},
             'composer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'native_pixels_per_metre':57.37,'gif_ms':1800,'author_review':'pending'}
    (OUT/'review_receipt.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
