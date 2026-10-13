"""Lossless labelled static comparisons; actual render pixels, no motion edits."""
from pathlib import Path
import argparse
import hashlib
import json
from PIL import Image,ImageDraw,ImageFont

ROOT=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/probe_media')
OWN=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--frames',nargs='+',type=int,choices=(120,150,180,210),default=[120,150,180,210])
    args=parser.parse_args()
    frames=args.frames
    freeze=json.loads((OWN/'COMPOSE_FREEZE.json').read_text())
    assert sha(__file__)==freeze['composer_sha256']
    outputs=[]
    for view in ('rear','right_side'):
        width=len(frames)*640;height=2*750+35
        sheet=Image.new('RGB',(width,height),(32,32,32));draw=ImageDraw.Draw(sheet)
        draw.text((10,5),'Matched native first cycle: R37 above / R38 damping probe below. Four stills do not prove motion.',fill='white')
        images=[]
        for row,label in enumerate(('R37','R38')):
            for column,frame in enumerate(frames):
                path=ROOT/f'{view}_{frame}_{label}.png';receipt=json.loads(path.with_suffix('.json').read_text())
                assert sha(path)==receipt['sha256'] and receipt['actual_native_frame']==frame and receipt['view']==view and receipt['label']==label
                assert receipt['pixel_guard']['passed'] and receipt['native_saves']==0
                with Image.open(path) as image:
                    assert image.size==(640,720)
                    sheet.paste(image.convert('RGB'),(column*640,35+row*750+30))
                draw.text((column*640+10,35+row*750+6),f'{label}  {view}  native {frame} / actor {frame+120}',fill='white')
                images.append(dict(path=str(path),sha256=sha(path),receipt_sha256=sha(path.with_suffix('.json'))))
        tag='_'.join(map(str,frames));out=ROOT/f'{view}_comparison_{tag}.png'
        assert not out.exists(),'Preserve prior comparison; use distinct explicit phase tag'
        sheet.save(out)
        outputs.append(dict(path=str(out),sha256=sha(out),dimensions=list(sheet.size),sources=images))
    receipt=ROOT/f'COMPARISON_{"_".join(map(str,frames))}.json'
    with receipt.open('x') as f:json.dump({'native_saves':0,'frames':frames,'outputs':outputs,'composer_sha256':sha(__file__),'interpretation':'Discrete first-cycle probe only. No complete motion, closure or author approval; original pixels copied exactly into labels.'},f,indent=2)
    print(json.dumps({'receipt':str(receipt),'outputs':[p['path'] for p in outputs]}))

if __name__=='__main__':main()
