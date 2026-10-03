"""Native shooting GIFs with the actual 39-entry / 1.95s shot timing."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).resolve().parents[2]/'review/shoot_shield_close_r61'
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
BG=(37,39,41)
def panel(path,label,size=512):
    im=Image.open(path).convert('RGBA')
    if im.size!=(size,size):im=im.resize((size,size),Image.Resampling.LANCZOS)
    dest=Image.new('RGB',(size,size+36),BG);dest.paste(im,(0,36),im)
    ImageDraw.Draw(dest).text((12,5),label,font=FONT,fill=(238,233,221));return dest
def save_gif(images,path):
    swatches=Image.new('RGB',(512,320),BG)
    for i,im in enumerate(images):swatches.paste(im.resize((64,64)),((i%8)*64,(i//8)*64))
    palette=swatches.quantize(colors=128,method=Image.Quantize.MEDIANCUT)
    frames=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in images]
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=50,loop=0,optimize=True,disposal=2)
    with Image.open(path) as gif:
        total=0
        for i in range(gif.n_frames):gif.seek(i);total+=gif.info['duration']
    assert total==1950,(path,total)
    assert path.stat().st_size<5*1024**2,(path,path.stat().st_size)
def main():
    r=json.loads((OUT/'receipt.json').read_text());assert len(r['frames'])==256
    for n,h in r['frames'].items():assert hashlib.sha256((OUT/n).read_bytes()).hexdigest()==h,n
    table=r['shot_table'];assert len(table)==39 and all(1<=p<=32 for p in table)
    # Report the measured world-Z rotations instead of assuming camera-relative
    # left/right from the historical directory identifiers.
    labels=dict(forward='Aim 1: 0 degrees',forward_right='Aim 2: +45 degrees',right='Aim 3: +90 degrees',rear_right='Aim 4: +135 degrees',rear='Aim 5: 180 degrees',rear_left='Aim 6: -135 degrees',left='Aim 7: -90 degrees',forward_left='Aim 8: -45 degrees')
    aims=[n for n,d in r['aims']]
    for name in aims:
        frames=[panel(OUT/'_frames'/name/f'{phase:02d}.png',labels[name]) for phase in table]
        save_gif(frames,OUT/f'{name}.gif')
    for group,names in [('forward_right_aims',aims[:4]),('rear_left_aims',aims[4:])]:
        frames=[]
        for phase in table:
            grid=Image.new('RGB',(768,840),BG)
            for i,n in enumerate(names):grid.paste(panel(OUT/'_frames'/n/f'{phase:02d}.png',labels[n],384),((i%2)*384,(i//2)*420))
            frames.append(grid)
        save_gif(frames,OUT/f'{group}.gif')
    # Complete motion proof sheets: all 32 phases, no reliance on GIF first frame.
    for name in aims:
        packed=Image.new('RGB',(1024,656),BG)
        for row in range(4):
            for col in range(8):
                phase=row*8+col+1
                packed.paste(panel(OUT/'_frames'/name/f'{phase:02d}.png',f'{phase:02d}',128),(col*128,row*164))
        packed.save(OUT/f'{name}_phases.jpg',quality=93)
    proof=Image.new('RGB',(1024,2192),BG)
    for i,name in enumerate(aims):proof.paste(panel(OUT/'_frames'/name/'21.png',labels[name]),((i%2)*512,(i//2)*548))
    proof.save(OUT/'full_draw_eight_aims.jpg',quality=94)
    (OUT/'media_receipt.json').write_text(json.dumps(dict(source_receipt_sha256=hashlib.sha256((OUT/'receipt.json').read_bytes()).hexdigest(),
        gifs={p.name:dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size,duration_ms=1950) for p in OUT.glob('*.gif')},
        no_generated_intermediate_frames=True,all_32_phases_rendered=True),indent=2),encoding='utf-8')
    print('R61 complete shooting previews composed with native shot timing')
if __name__=='__main__':main()
