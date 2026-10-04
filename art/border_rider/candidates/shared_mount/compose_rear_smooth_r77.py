"""Complete newly authored native R77 playback; no bitmap inbetweens."""
import sys,json,hashlib,shutil
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import compose_shoot_shield_close_r61 as media
OUT=HERE.parents[1]/'review/rear_smooth_r77'
BEFORE=HERE.parents[1]/'review/rear_turn_r76'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save_gif(images,path,duration):
    swatches=Image.new('RGB',(512,((len(images)+7)//8)*64),media.BG)
    for i,im in enumerate(images):swatches.paste(im.resize((64,64)),((i%8)*64,(i//8)*64))
    palette=swatches.quantize(colors=128,method=Image.Quantize.MEDIANCUT)
    frames=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in images]
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=50,loop=0,optimize=True,disposal=2)
    with Image.open(path) as gif:
        total=0
        for i in range(gif.n_frames):gif.seek(i);total+=gif.info['duration']
        assert total==duration
    assert path.stat().st_size<5*1024*1024

def main():
    receipt=OUT/'review_receipt.json';r=json.loads(receipt.read_text());assert r['checks_pass']
    for p,h in r['frames'].items():assert sha(OUT/p)==h
    count=len(r['checks'])
    for view,name in [('front_left','rear_smooth_front.gif'),('rear_left','rear_smooth_rear.gif')]:
        panels=[media.panel(OUT/'_frames'/view/'rear'/f'{phase:02d}.png','Rear shot / '+view.replace('_',' '),416) for phase in range(1,count+1)]
        save_gif(panels,OUT/name,r['duration_ms'])
    for view in ('front_left','rear_left'):
        sheet=Image.new('RGB',(960,32+((count+9)//10)*132),media.BG)
        ImageDraw.Draw(sheet).text((8,4),'R77 / '+view+' / complete 4.15-second native cycle',font=media.FONT,fill=(238,233,221))
        for phase in range(1,count+1):sheet.paste(media.panel(OUT/'_frames'/view/'rear'/f'{phase:02d}.png',f'{(phase-1)*.05:.2f}s',96),(((phase-1)%10)*96,32+((phase-1)//10)*132))
        sheet.save(OUT/f'{view}_phases.jpg',quality=96)
    before=json.loads((BEFORE/'media_receipt.json').read_text());assert sha(BEFORE/'rear_left_turn.gif')==before['gifs']['rear_left_turn.gif']['sha256']
    shutil.copyfile(BEFORE/'rear_left_turn.gif',OUT/'before_r76.gif')
    (OUT/'media_receipt.json').write_text(json.dumps(dict(source_receipt_sha256=sha(receipt),before_receipt_sha256=sha(BEFORE/'media_receipt.json'),generated_bitmap_intermediates=False,new_native_pose_interpolation=True,gifs={p.name:dict(sha256=sha(p),bytes=p.stat().st_size,duration_ms=1950 if p.name=='before_r76.gif' else r['duration_ms']) for p in OUT.glob('*.gif')}),indent=2),encoding='utf-8')
if __name__=='__main__':main()
