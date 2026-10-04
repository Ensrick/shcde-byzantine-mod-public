"""Compose only verified native whole-cycle views and fixed-camera comparisons."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import compose_shoot_shield_close_r61 as media
OUT=HERE.parents[1]/'review/bow_elbow_r67'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    receipt=OUT/'review_receipt.json';r=json.loads(receipt.read_text())
    assert r['checks_pass'],'Do not present a failed check receipt as a finished review'
    for p,h in r['frames'].items():assert sha(OUT/p)==h,p
    for view in ('front','left','left_rear','right','game'):
        sheet=Image.new('RGB',(1024,656),media.BG)
        for p in range(1,33):sheet.paste(media.panel(OUT/'_frames'/view/f'{p:02d}.png',f'{view} {p:02d}',128),(((p-1)%8)*128,((p-1)//8)*164))
        sheet.save(OUT/f'{view}_phases.jpg',quality=96)
        media.save_gif([media.panel(OUT/'_frames'/view/f'{p:02d}.png',f'R67 {view}') for p in r['shot_table']],OUT/f'{view}.gif')
    panels=[]
    for p in r['shot_table']:
        im=Image.new('RGB',(896,484),media.BG)
        for i,v in enumerate(('front','right')):im.paste(media.panel(OUT/'_frames'/v/f'{p:02d}.png',v,448),(448*i,0))
        panels.append(im)
    media.save_gif(panels,OUT/'front_right.gif')
    sheet=Image.new('RGB',(1024,1096),media.BG)
    for j,v in enumerate(('front','right')):
        for i,version in enumerate(('before','after')):
            path=OUT/'_frames'/'before'/v/'04.png' if version=='before' else OUT/'_frames'/v/'04.png'
            sheet.paste(media.panel(path,f'{version}: arrow reach, {v}'),(i*512,j*548))
    sheet.save(OUT/'elbow_comparison.jpg',quality=96)
    (OUT/'media_receipt.json').write_text(json.dumps(dict(source_receipt_sha256=sha(receipt),native_phases=32,shot_duration_ms=1950,generated_inbetweens=False,
        gifs={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in OUT.glob('*.gif')}),indent=2))
if __name__=='__main__':main()
