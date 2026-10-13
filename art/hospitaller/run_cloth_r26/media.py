"""Native palette proof sheets; preserve the render's materials and alpha."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--render',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--palette',type=Path,required=True)
    parser.add_argument('--font',type=Path,required=True)
    parser.add_argument('--label',default='R26 mantle test; cloak unchanged; not accepted')
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    report=json.loads((args.render/'render.json').read_text())
    assert not report['live_physics']
    assert sha(args.palette)=='b75f8ed4d0b9e99d7efbf002212c967abe9511d6e365487d647ff78fb7c55321'
    rgb=np.array(json.loads(args.palette.read_text())['colours'][1]['rgb'])
    w,h=report['dimensions']
    font=ImageFont.truetype(str(args.font),20)
    paths=[]
    for index,phase in enumerate(report['frames']):
        canvas=Image.new('RGB',(w*len(report['views']),h+58),(36,40,42))
        draw=ImageDraw.Draw(canvas)
        draw.text((12,8),args.label+f' | source frame {phase:g}',font=font,fill='#eceff0')
        for column,view in enumerate(report['views']):
            inputs=[args.render/f'{stage}_clothed_{view}_{index:03d}.png' for stage in ('neutral','mask')]
            neutral,mask=[np.array(Image.open(path).convert('RGBA')) for path in inputs]
            assert neutral.shape==(h,w,4) and np.array_equal(neutral[:,:,3],mask[:,:,3])
            assert np.count_nonzero(neutral[:,:,3])>1000
            amount=mask[:,:,:1]/255.
            neutral[:,:,:3]=np.rint(neutral[:,:,:3]*(1.-amount+amount*rgb)).clip(0,255).astype('uint8')
            panel=Image.new('RGBA',(w,h),(36,40,42,255))
            panel.alpha_composite(Image.fromarray(neutral))
            canvas.paste(panel.convert('RGB'),(column*w,58))
            draw.text((column*w+12,34),view,font=font,fill='#eceff0')
        path=args.out/f'frame_{index:03d}.png'
        canvas.save(path)
        paths.append(dict(path=str(path),sha256=sha(path),source_phase=phase))
    (args.out/'media.json').write_text(json.dumps(dict(candidate_sha256=report['candidate_sha256'],
        label=args.label,outputs=paths,palette_sha256=sha(args.palette),author_accepted=False),indent=2)+'\n')


if __name__=='__main__':
    main()
