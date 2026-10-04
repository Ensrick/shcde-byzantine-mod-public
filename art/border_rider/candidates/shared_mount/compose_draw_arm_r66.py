"""Native review frames; no AI edits or raster-generated inbetweens."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import compose_shoot_shield_close_r61 as media
OUT=HERE.parents[1]/'review/draw_arm_r66'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    probe='--probe' in sys.argv;folder='_probe' if probe else '_frames'
    receipt=OUT/('probe_receipt.json' if probe else 'review_receipt.json');r=json.loads(receipt.read_text())
    for p,h in r['frames'].items():assert sha(OUT/p)==h,p
    phases=[x['phase'] for x in r['checks']]
    for view in ('front','right','rear','game'):
        size=256 if probe else 128;cols=5 if probe else 8;rows=(len(phases)+cols-1)//cols
        sheet=Image.new('RGB',(cols*size,rows*(size+36)),media.BG)
        for j,p in enumerate(phases):sheet.paste(media.panel(OUT/folder/view/f'{p:02d}.png',f'{view} {p:02d}',size),((j%cols)*size,(j//cols)*(size+36)))
        sheet.save(OUT/f'{view}_{"probe" if probe else "phases"}.jpg',quality=96)
        if not probe:media.save_gif([media.panel(OUT/folder/view/f'{p:02d}.png',f'R66 {view}') for p in r['shot_table']],OUT/f'{view}.gif')
    if not probe:
        panels=[]
        for p in r['shot_table']:
            im=Image.new('RGB',(896,484),media.BG)
            for i,v in enumerate(('front','right')):im.paste(media.panel(OUT/folder/v/f'{p:02d}.png',v,448),(448*i,0))
            panels.append(im)
        media.save_gif(panels,OUT/'front_right.gif')
        (OUT/'media_receipt.json').write_text(json.dumps(dict(source_receipt_sha256=sha(receipt),native_phases=32,shot_duration_ms=1950,generated_inbetweens=False,
            gifs={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in OUT.glob('*.gif')}),indent=2))
if __name__=='__main__':main()
