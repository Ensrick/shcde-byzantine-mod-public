"""Native RGB review panels; exact framing, paired alpha and publish readback."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--views', type=Path, required=True)
    parser.add_argument('--diagnostic', type=Path, required=True)
    parser.add_argument('--palette', type=Path, required=True)
    parser.add_argument('--font', required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--publish', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    rgb = np.array(json.loads(args.palette.read_text())['colours'][1]['rgb'])
    title = ImageFont.truetype(args.font, 25)
    label = ImageFont.truetype(args.font, 19)
    small = ImageFont.truetype(args.font, 16)
    checks = []

    def panel(folder, view):
        path = folder / f'neutral_{view}_270.png'
        mask_path = folder / f'mask_{view}_270.png'
        image = np.array(Image.open(path).convert('RGBA'))
        mask = np.array(Image.open(mask_path).convert('RGBA'))
        y,x = np.where(image[:,:,3] > 0)
        assert len(x) > 1000 and np.array_equal(image[:,:,3],mask[:,:,3]), path
        margin = int(min(x.min(),y.min(),image.shape[1]-1-x.max(),image.shape[0]-1-y.max()))
        assert margin >= 8, (path, margin)
        amount = mask[:,:,:1]/255
        image[:,:,:3] = np.rint(image[:,:,:3]*(1-amount+amount*rgb)).clip(0,255).astype('uint8')
        checks.append(dict(folder=folder.name,view=view,nonblank_pixels=len(x),unclipped_margin=margin,
                           neutral_sha256=sha(path),mask_sha256=sha(mask_path),alpha_identical=True))
        result = Image.new('RGBA',(image.shape[1],image.shape[0]),(216,224,227,255))
        result.alpha_composite(Image.fromarray(image))
        return result.convert('RGB')

    def sheet(name, folder, views, heading, footer, columns=3):
        rows = (len(views)+columns-1)//columns
        output = Image.new('RGB',(columns*530,rows*650+90),(243,246,247))
        draw = ImageDraw.Draw(output)
        draw.text((18,12),heading,font=title,fill='#24343b')
        for index, view in enumerate(views):
            x, y = 5+(index%columns)*530,65+(index//columns)*650
            output.paste(panel(folder,view),(x,y))
            draw.text((x+10,y-24),view.replace('_',' ').title(),font=label,fill='#24343b')
        draw.text((18,output.height-23),footer,font=small,fill='#51636b')
        output.save(args.out/name)

    sheet('Crusader_Relaxed_Rest_R6.png',args.views,['front','right','front_left'],
          'Relaxed rest / whole sword another 10% larger',
          'Sword down beside hip. Shield clear of helmet. Native red. Static pose review, not installed.')
    sheet('Crusader_Relaxed_Rest_All_Angles_R6.png',args.views,['front','right','front_left','left','back'],
          'Relaxed rest / five fixed angles',
          'New frozen static cloak and mantle fit. Combat and mounting source checkpoints unchanged.')
    sheet('Crusader_Relaxed_Rest_Arms_R6.png',args.diagnostic,['front','right','oblique'],
          'Relaxed rest / unobstructed arms and grip',
          'Shield and outer garments hidden only in these diagnostic renders. Original fingers retained.')
    published = []
    for path in args.out.glob('*.png'):
        target = args.publish/path.name
        assert not target.exists(), 'Refuse overwrite: '+str(target)
        shutil.copy2(path,target)
        assert sha(target)==sha(path)
        published.append(dict(name=path.name,sha256=sha(path),dimensions=list(Image.open(path).size)))
    (args.out/'checks.json').write_text(json.dumps(dict(native_red_rgb=rgb.tolist(),
        palette_sha256=sha(args.palette),panels=checks,published=published),indent=2)+'\n')
    print(json.dumps(published),flush=True)


if __name__ == '__main__':
    main()
