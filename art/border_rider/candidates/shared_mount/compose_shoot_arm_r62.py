"""Review native complete action at unchanged 39-entry shooting timing."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import compose_shoot_shield_close_r61 as media
OUT=HERE.parents[1]/'review/shoot_arm_r62'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    r=json.loads((OUT/'full_review_receipt.json').read_text());assert len(r['checks'])==32
    for name,h in r['frames'].items():assert sha(OUT/name)==h,name
    table=r['shot_table'];assert len(table)==39
    for view,label in [('front','Front'),('side','Bow-arm side'),('quarter','Close quarter'),('game','Game view')]:
        frames=[media.panel(OUT/'_frames'/view/f'{p:02d}.png',label) for p in table]
        media.save_gif(frames,OUT/f'{view}.gif')
        sheet=Image.new('RGB',(1024,656),media.BG)
        for p in range(1,33):sheet.paste(media.panel(OUT/'_frames'/view/f'{p:02d}.png',f'{p:02d}',128),(((p-1)%8)*128,((p-1)//8)*164))
        sheet.save(OUT/f'{view}_phases.jpg',quality=94)
    panels=[]
    for p in table:
        im=Image.new('RGB',(896,484),media.BG)
        for i,v in enumerate(('front','side')):im.paste(media.panel(OUT/'_frames'/v/f'{p:02d}.png',v,448),(448*i,0))
        panels.append(im)
    media.save_gif(panels,OUT/'front_side.gif')
    for p in (9,21,28):
        im=Image.new('RGB',(1024,548),media.BG)
        for i,v in enumerate(('before_quarter','quarter')):im.paste(media.panel(OUT/'_frames'/v/f'{p:02d}.png','Before' if i==0 else 'R62 candidate'),(512*i,0))
        im.save(OUT/f'comparison_{p:02d}.jpg',quality=94)
    im=Image.new('RGB',(1536,548),media.BG)
    for i,v in enumerate(('front','side','quarter')):im.paste(media.panel(OUT/'_frames'/('unobstructed_'+v)/'21.png',v+' — shield hidden'),(512*i,0))
    im.save(OUT/'unobstructed_arm.jpg',quality=94)
    report=dict(source_receipt_sha256=sha(OUT/'full_review_receipt.json'),native_phases=32,shot_duration_ms=1950,
        generated_inbetween_poses=False,gifs={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in OUT.glob('*.gif')})
    (OUT/'media_receipt.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('R62 full motion review composed')
if __name__=='__main__':main()
