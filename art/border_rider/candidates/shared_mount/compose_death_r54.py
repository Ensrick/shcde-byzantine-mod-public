"""Compose only native R54 Cycles samples; hold the corpse for review."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
OUT=REPO/'art/border_rider/review/death_r54'
VIEWS=('game','side','opposite')
LABELS=('Game angle','Side','Opposite quarter')
FRAMES=list(range(1,74,2))
DURATIONS=[50]*36+[1000]
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
BG=(38,40,42)

def image(view,f):
    with Image.open(OUT/'_work/frames'/view/f'{f:03d}.png') as source:
        rgba=source.convert('RGBA');assert rgba.size==(480,480)
        bbox=rgba.getchannel('A').getbbox()
        assert bbox and min(bbox[:2])>1 and max(bbox[2:])<479,(view,f,bbox)
    canvas=Image.new('RGB',(480,512),BG);canvas.paste(rgba,(0,32),rgba)
    ImageDraw.Draw(canvas).text((12,5),LABELS[VIEWS.index(view)],font=FONT,fill=(235,232,220))
    return canvas

def strip(f):
    canvas=Image.new('RGB',(1440,512),BG)
    for i,v in enumerate(VIEWS):canvas.paste(image(v,f),(i*480,0))
    return canvas

def main():
    assert json.loads((OUT/'saved_checks.json').read_text())['passed']
    sheet=Image.new('RGB',(1440,512*6),BG)
    for i,f in enumerate((1,15,25,39,53,73)):sheet.paste(strip(f),(0,i*512))
    palette=sheet.quantize(colors=256)
    receipt={}
    for view in (*VIEWS,'three_views'):
        frames=[(strip(f) if view=='three_views' else image(view,f)).quantize(palette=palette,dither=Image.Dither.NONE) for f in FRAMES]
        p=OUT/f'death_{view}.gif'
        frames[0].save(p,save_all=True,append_images=frames[1:],duration=DURATIONS,loop=0,optimize=False,disposal=2)
        with Image.open(p) as saved:
            duration=0
            for i in range(saved.n_frames):saved.seek(i);saved.load();duration+=saved.info['duration']
            assert saved.n_frames==37 and duration==2800
        assert p.stat().st_size<5*1024*1024
        receipt[p.name]=dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size,frames=37,duration_ms=2800)
    sheet.save(OUT/'death_keyframes.jpg',quality=94)
    (OUT/'media_receipt.json').write_text(json.dumps(dict(media=receipt,
        render='Native Cycles atlas-light 480px views; alpha composed onto neutral background; no generated frames or sprite repaint.',
        timing='40fps baked action sampled every two frames: 1.8s fall, 1s corpse hold. GIF repeats for review only.'),indent=2),encoding='utf-8')
    print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()
