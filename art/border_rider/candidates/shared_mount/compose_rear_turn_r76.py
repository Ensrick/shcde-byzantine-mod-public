"""R76 native rear cycle with exact R75 before images for comparison."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import compose_shoot_shield_close_r61 as media
OUT=HERE.parents[1]/'review/rear_turn_r76'
BEFORE=HERE.parents[1]/'review/shoot_directions_r75'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    receipt=OUT/'review_receipt.json';r=json.loads(receipt.read_text())
    old=json.loads((BEFORE/'review_receipt.json').read_text())
    old['frames']={Path(k).as_posix():v for k,v in old['frames'].items()}
    assert r['checks_pass'] and len(r['frames'])==64
    for p,h in r['frames'].items():assert sha(OUT/p)==h,p
    before_hashes={}
    for view in ('front_left','rear_left'):
        sheet=Image.new('RGB',(1024,688),media.BG)
        ImageDraw.Draw(sheet).text((12,4),'Rear through left / '+view+' / all 32 phases',font=media.FONT,fill=(238,233,221))
        for phase in range(1,33):
            rel=f'_frames/{view}/rear/{phase:02d}.png'
            assert sha(BEFORE/rel)==old['frames'][rel]
            before_hashes[rel]=old['frames'][rel]
            sheet.paste(media.panel(OUT/rel,f'{phase:02d}',128),(((phase-1)%8)*128,32+((phase-1)//8)*164))
        sheet.save(OUT/f'{view}_phases.jpg',quality=96)
    panels=[];comparison=[]
    for phase in r['shot_table']:
        im=Image.new('RGB',(896,484),media.BG)
        for k,v in enumerate(('front_left','rear_left')):
            im.paste(media.panel(OUT/'_frames'/v/'rear'/f'{phase:02d}.png','Rear through left / '+v.replace('_',' '),448),(k*448,0))
        panels.append(im)
        im=Image.new('RGB',(896,484),media.BG)
        for k,(folder,label) in enumerate(((BEFORE,'Before: through right'),(OUT,'Now: through left'))):
            im.paste(media.panel(folder/'_frames/front_left/rear'/f'{phase:02d}.png',label,448),(k*448,0))
        comparison.append(im)
    media.save_gif(panels,OUT/'rear_left_turn.gif')
    media.save_gif(comparison,OUT/'before_after.gif')
    full=Image.new('RGB',(1024,548),media.BG)
    for k,v in enumerate(('front_left','rear_left')):full.paste(media.panel(OUT/'_frames'/v/'rear/21.png',v.replace('_',' ')),(k*512,0))
    full.save(OUT/'full_draw.jpg',quality=96)
    (OUT/'media_receipt.json').write_text(json.dumps(dict(source_receipt_sha256=sha(receipt),before_receipt_sha256=sha(BEFORE/'review_receipt.json'),before_frames_verified=before_hashes,native_phases=32,shot_duration_ms=1950,generated_inbetweens=False,gifs={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in OUT.glob('*.gif')}),indent=2),encoding='utf-8')
if __name__=='__main__':main()
