"""Four-second GIFs and keyframes from actual atlas-path native R52 renders."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
OUT=REPO/'art/border_rider/review/victory_r52'
VIEWS=('game','shield_side','weapon_side')
LABELS=('Game angle','Shield side','Weapon side')
FRAMES=list(range(1,97,2))
DURATIONS=[80,80,90]*16
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',21)
BG=(38,40,42)

def frame(view,n):
    with Image.open(OUT/'_work/frames'/view/f'{n:03d}.png') as source:
        source.load()
        assert source.size==(440,440)
        rgba=source.convert('RGBA')
        bbox=rgba.getchannel('A').getbbox()
        assert bbox and bbox[0]>1 and bbox[1]>1 and bbox[2]<439 and bbox[3]<439,(view,n,'clipped figure')
    image=Image.new('RGB',(440,472),BG)
    image.paste(rgba,(0,32),rgba)
    ImageDraw.Draw(image).text((12,5),LABELS[VIEWS.index(view)],fill=(235,232,220),font=FONT)
    return image

def strip(n):
    sheet=Image.new('RGB',(1320,472),BG)
    for i,view in enumerate(VIEWS):sheet.paste(frame(view,n),(440*i,0))
    return sheet

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    assert (OUT/'saved_checks.json').exists()
    palette_sheet=Image.new('RGB',(1320,472*6),BG)
    keys=(1,19,31,43,67,95)
    for i,n in enumerate(keys):palette_sheet.paste(strip(n),(0,i*472))
    palette=palette_sheet.quantize(colors=256)
    receipts={}
    for view in (*VIEWS,'three_views'):
        frames=[(strip(n) if view=='three_views' else frame(view,n)).quantize(palette=palette,dither=Image.Dither.NONE) for n in FRAMES]
        path=OUT/f'victory_{view}.gif'
        frames[0].save(path,save_all=True,append_images=frames[1:],duration=DURATIONS,loop=0,optimize=False,disposal=2)
        with Image.open(path) as saved:
            durations=[]
            for i in range(saved.n_frames):saved.seek(i);saved.load();durations.append(saved.info['duration'])
            assert saved.n_frames==48 and sum(durations)==4000,(view,saved.n_frames,durations)
        assert path.stat().st_size<5*1024*1024
        receipts[path.name]={'sha256':sha(path),'bytes':path.stat().st_size,'duration_ms':4000,'frames':48}
    still=Image.new('RGB',(1320,472*3),BG)
    for i,n in enumerate((1,19,31)):still.paste(strip(n),(0,472*i))
    still.save(OUT/'victory_keyframes.jpg',quality=94)
    receipts['victory_keyframes.jpg']={'sha256':sha(OUT/'victory_keyframes.jpg')}
    (OUT/'media_receipt.json').write_text(json.dumps({'media':receipts,
        'source_frames':[1,95,2],'rendered_views':list(VIEWS),'timing':'97-key action at 24 fps; sampled every two frames; exact 4-second GIF period',
        'pixel_processing':'Native renders composited onto neutral review background and GIF global palette only; no sprite repainting.'},indent=2),encoding='utf-8')
    print(json.dumps(receipts,indent=2))

if __name__=='__main__':main()
