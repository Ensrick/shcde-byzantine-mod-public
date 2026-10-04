"""Compose native R65 images only; no generative sprite editing."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import compose_shoot_shield_close_r61 as media
OUT=HERE.parents[1]/'review/bow_unroll_r65'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    probe='--probe' in sys.argv;folder='_probe' if probe else '_frames'
    receipt=OUT/('probe_receipt.json' if probe else 'review_receipt.json');r=json.loads(receipt.read_text())
    for p,h in r['frames'].items():assert sha(OUT/p)==h,p
    prior=OUT.parent/'bow_flex_r64'
    old=json.loads((prior/'review_receipt.json').read_text())
    old_images={k.replace('\\','/'):v for k,v in old['frames'].items()}
    assert sha(prior/'_frames/equipment/21.png')==old_images['_frames/equipment/21.png']
    comparison=Image.new('RGB',(1024,548),media.BG)
    for i,(v,label) in enumerate([('previous','R64: recurved ends remain'),('equipment','R65: one curved arc under draw')]):
        comparison.paste(media.panel(prior/'_frames/equipment/21.png' if v=='previous' else OUT/folder/v/'21.png',label),(i*512,0))
    comparison.save(OUT/('probe_equipment_comparison.jpg' if probe else 'equipment_comparison.jpg'),quality=96)
    if probe:
        sheet=Image.new('RGB',(1536,1096),media.BG)
        for i,p in enumerate((9,16,21,22,28,32)):sheet.paste(media.panel(OUT/folder/'quarter'/f'{p:02d}.png',f'Phase {p}'),((i%3)*512,(i//3)*548))
        sheet.save(OUT/'probe_quarter.jpg',quality=94)
        return
    table=r['shot_table']
    for view,label in [('front','Front'),('side','Bow-arm side'),('quarter','R65 — shooting equipment'),('game','Game angle')]:
        media.save_gif([media.panel(OUT/folder/view/f'{p:02d}.png',label) for p in table],OUT/f'{view}.gif')
        sheet=Image.new('RGB',(1024,656),media.BG)
        for p in range(1,33):sheet.paste(media.panel(OUT/folder/view/f'{p:02d}.png',f'{p:02d}',128),(((p-1)%8)*128,((p-1)//8)*164))
        sheet.save(OUT/f'{view}_phases.jpg',quality=95)
    panels=[]
    for p in table:
        im=Image.new('RGB',(896,484),media.BG)
        for i,v in enumerate(('front','side')):im.paste(media.panel(OUT/folder/v/f'{p:02d}.png',v,448),(448*i,0))
        panels.append(im)
    media.save_gif(panels,OUT/'front_side.gif')
    # Real low-res native render plus nearest-neighbor enlargement: no invented
    # resolution. The 512px close view is a different camera, not native proof.
    extra=OUT/'readability_receipt.json'
    if extra.exists():
        e=json.loads(extra.read_text());assert e['source_review_sha256']==sha(receipt)
        for p,h in e['frames'].items():assert sha(OUT/p)==h,p
    sheet=Image.new('RGB',(1536,824),media.BG)
    for i,p in enumerate((16,18,21)):
        view='native_side' if extra.exists() else 'native_sprite'
        im=Image.open(OUT/folder/view/f'{p:02d}.png').convert('RGBA');assert im.size==(256,256)
        draw=ImageDraw.Draw(sheet);draw.text((i*512+12,4),f'Phase {p}: 57.37 px/m / 2x',font=media.FONT,fill=(240,232,220))
        sheet.paste(im,(i*512+128,36),im);zoom=im.resize((512,512),Image.Resampling.NEAREST);sheet.paste(zoom,(i*512,300),zoom)
    sheet.save(OUT/'native_sprite_readability.png')
    out=dict(source_receipt_sha256=sha(receipt),native_phases=32,shot_duration_ms=1950,
        gifs={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in OUT.glob('*.gif')},
        readability_receipt_sha256=sha(extra) if extra.exists() else None,generated_inbetweens=False)
    (OUT/'media_receipt.json').write_text(json.dumps(out,indent=2))
    print('R65 complete native shooting review composed')
if __name__=='__main__':main()
