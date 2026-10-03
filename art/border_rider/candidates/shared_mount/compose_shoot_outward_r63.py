"""R63 review media from verified native images, original 1.95-second timing."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import compose_shoot_shield_close_r61 as media
OUT=HERE.parents[1]/'review/shoot_outward_r63'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    initial='--initial' in sys.argv
    receipt=OUT/('full_review_receipt.json' if initial else 'final_review_receipt.json')
    folder='_frames' if initial else '_frames_final';prefix='' if initial else 'final_'
    r=json.loads(receipt.read_text());assert len(r['checks'])==32
    for name,h in r['frames'].items():assert sha(OUT/name)==h,name
    table=r['shot_table'];assert len(table)==39
    for view,label in [('front','Front'),('side','Bow-arm side'),('quarter','Outward shield — close'),('game','Game view')]:
        media.save_gif([media.panel(OUT/folder/view/f'{p:02d}.png',label) for p in table],OUT/f'{prefix}{view}.gif')
        sheet=Image.new('RGB',(1024,656),media.BG)
        for p in range(1,33):sheet.paste(media.panel(OUT/folder/view/f'{p:02d}.png',f'{p:02d}',128),(((p-1)%8)*128,((p-1)//8)*164))
        sheet.save(OUT/f'{prefix}{view}_phases.jpg',quality=94)
    panels=[]
    for p in table:
        im=Image.new('RGB',(896,484),media.BG)
        for i,v in enumerate(('front','side')):im.paste(media.panel(OUT/folder/v/f'{p:02d}.png',v,448),(448*i,0))
        panels.append(im)
    media.save_gif(panels,OUT/f'{prefix}front_side.gif')
    for p in (9,21,28):
        im=Image.new('RGB',(1024,548),media.BG)
        for i,v in enumerate(('before_quarter','quarter')):im.paste(media.panel(OUT/folder/v/f'{p:02d}.png','Before — R62' if i==0 else 'Outward — R63'),(512*i,0))
        im.save(OUT/f'{prefix}comparison_{p:02d}.jpg',quality=94)
    im=Image.new('RGB',(1536,548),media.BG)
    for i,v in enumerate(('front','side','quarter')):im.paste(media.panel(OUT/folder/('unobstructed_'+v)/'21.png',v+' — shield hidden'),(512*i,0))
    im.save(OUT/f'{prefix}unobstructed_arm.jpg',quality=94)
    (OUT/f'{prefix}media_receipt.json').write_text(json.dumps(dict(source_receipt_sha256=sha(receipt),
        native_phases=32,shot_duration_ms=1950,gifs={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in OUT.glob(prefix+'*.gif')},
        generated_inbetween_images=False),indent=2),encoding='utf-8')
    print('R63 complete native shooting review composed')
if __name__=='__main__':main()
