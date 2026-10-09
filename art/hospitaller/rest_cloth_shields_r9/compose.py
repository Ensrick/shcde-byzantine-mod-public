"""Fixed-camera native-palette sheets and hash-verified Downloads publication."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

LABELS = {'templar_heater':'Heater 1', 'medieval_heater':'Heater 2',
          'crusader_kite':'Crusader Kite', 'triangular_kite':'Triangular Kite'}


def sha(path):
    return hashlib.file_digest(path.open('rb'), 'sha256').hexdigest()


def panel(folder, view, rgb):
    neutral, mask = [folder/f'{s}_{view}_270.png' for s in ('neutral', 'mask')]
    pixels, coverage = [np.array(Image.open(p).convert('RGBA')) for p in (neutral, mask)]
    assert pixels.shape == coverage.shape == (620,520,4)
    assert np.array_equal(pixels[:,:,3], coverage[:,:,3])
    y,x = np.where(pixels[:,:,3] > 0)
    assert len(x)>1000
    margin = int(min(x.min(), y.min(), 519-x.max(), 619-y.max()))
    assert margin >= 8, (folder, view, margin)
    amount = coverage[:,:,:1]/255
    pixels[:,:,:3] = np.rint(pixels[:,:,:3]*(1-amount+amount*rgb)).clip(0,255).astype('uint8')
    base = Image.new('RGBA',(520,620),(216,224,227,255))
    base.alpha_composite(Image.fromarray(pixels))
    return base.convert('RGB'), dict(folder=str(folder), view=view, margin=margin,
        alpha_identical=True, nonblank_pixels=len(x), neutral_sha256=sha(neutral), mask_sha256=sha(mask))


def main():
    parser = argparse.ArgumentParser()
    for name in ('views','before','palette','out','publish'):
        parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    rgb = np.array(json.loads(args.palette.read_text())['colours'][1]['rgb'])
    title = ImageFont.truetype('C:/Windows/Fonts/arial.ttf',25)
    label = ImageFont.truetype('C:/Windows/Fonts/arial.ttf',19)
    small = ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
    checks = []

    def sheet(name, heading, cells, columns=3):
        rows = (len(cells)+columns-1)//columns
        result = Image.new('RGB',(columns*530,rows*650+90),(243,246,247))
        draw = ImageDraw.Draw(result)
        draw.text((18,12),heading,font=title,fill='#24343b')
        for i,(folder,view,text) in enumerate(cells):
            image,check = panel(folder,view,rgb)
            checks.append(check)
            x,y = 5+(i%columns)*530,65+(i//columns)*650
            result.paste(image,(x,y))
            draw.text((x+10,y-24),text,font=label,fill='#24343b')
        draw.text((18,result.height-23),'Approved body/grip retained. Native red. Static garment fit; full motion and game not tested.',
                  font=small,fill='#51636b')
        result.save(args.out/name)

    sheet('Crusader_Clothed_Four_Shields_R9.png','Clothed sword-and-shield rest / four shapes',
          [(args.views/s,'front',label) for s,label in LABELS.items()],4)
    for shape,name in LABELS.items():
        sheet(f'Crusader_Clothed_{shape}_R9.png',name+' / five fixed angles',
              [(args.views/shape,v,v.replace('_',' ').title()) for v in ('front','right','front_left','left','back')])
    sheet('Crusader_Mantle_Before_After_R9.png','Mantle fit / matched right and rear views',
          [(folder,view,label) for view in ('right','back') for folder,label in
           ((args.before,'Before / arm intersections'),(args.views/'templar_heater','After / fitted mantle'))],2)
    published = []
    for path in sorted(args.out.glob('*.png')):
        dest = args.publish/path.name
        assert not dest.exists(), 'Refuse overwrite: '+str(dest)
        shutil.copy2(path,dest)
        assert sha(dest)==sha(path)
        published.append(dict(path=str(dest),sha256=sha(dest),dimensions=list(Image.open(dest).size)))
    (args.out/'checks.json').write_text(json.dumps(dict(native_rgb=rgb.tolist(),
        palette_sha256=sha(args.palette),panels=checks,published=published),indent=2)+'\n')
    print('PUBLISHED',json.dumps(published),flush=True)


if __name__ == '__main__':
    main()
