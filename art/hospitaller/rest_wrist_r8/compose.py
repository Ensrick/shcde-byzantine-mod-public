"""Native palette review sheets; unchanged render alpha and verified publication."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def main():
    parser=argparse.ArgumentParser()
    for name in ('views','diagnostic','before','palette','out','publish'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--font',required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    rgb=np.array(json.loads(args.palette.read_text())['colours'][1]['rgb'])
    title=ImageFont.truetype(args.font,25)
    label=ImageFont.truetype(args.font,19)
    small=ImageFont.truetype(args.font,16)
    checks=[]

    def panel(folder,view):
        path=folder/f'neutral_{view}_270.png'
        mask=folder/f'mask_{view}_270.png'
        pixels=np.array(Image.open(path).convert('RGBA'))
        coverage=np.array(Image.open(mask).convert('RGBA'))
        assert np.array_equal(pixels[:,:,3],coverage[:,:,3])
        y,x=np.where(pixels[:,:,3]>0)
        assert len(x)>1000
        margin=int(min(x.min(),y.min(),pixels.shape[1]-1-x.max(),pixels.shape[0]-1-y.max()))
        assert margin>=8, (view,margin)
        amount=coverage[:,:,:1]/255
        pixels[:,:,:3]=np.rint(pixels[:,:,:3]*(1-amount+amount*rgb)).clip(0,255).astype('uint8')
        base=Image.new('RGBA',(pixels.shape[1],pixels.shape[0]),(216,224,227,255))
        base.alpha_composite(Image.fromarray(pixels))
        checks.append(dict(folder=folder.name,view=view,margin=margin,nonblank_pixels=len(x),
                           neutral_sha256=sha(path),mask_sha256=sha(mask),alpha_identical=True))
        return base.convert('RGB')

    def sheet(name,folder,views,heading,footer):
        rows=(len(views)+2)//3
        result=Image.new('RGB',(1590,rows*650+90),(243,246,247))
        draw=ImageDraw.Draw(result)
        draw.text((18,12),heading,font=title,fill='#24343b')
        for index,view in enumerate(views):
            x,y=5+(index%3)*530,65+(index//3)*650
            result.paste(panel(folder,view),(x,y))
            draw.text((x+10,y-24),view.replace('_',' ').title(),font=label,fill='#24343b')
        draw.text((18,result.height-23),footer,font=small,fill='#51636b')
        result.save(args.out/name)

    sheet('Crusader_Rest_Wrist_R8B.png',args.views,['front','right','front_left'],
          'Relaxed rest / neutral wrist, blade down-forward',
          'Original equipment size and left shield retained. Native red. Static review, not installed.')
    sheet('Crusader_Rest_Wrist_All_Angles_R8B.png',args.views,['front','right','front_left','left','back'],
          'Relaxed rest / five fixed angles',
          'Sword follows the original fist. Elbow limits unchanged. Existing static garments retained.')
    sheet('Crusader_Rest_Wrist_Arms_R8B.png',args.diagnostic,['front','right','oblique'],
          'Right wrist correction / unobstructed arms',
          'Shield, cloak and mantle hidden only in these diagnostic views. Original mesh and fingers retained.')
    comparison=Image.new('RGB',(1060,740),(243,246,247))
    draw=ImageDraw.Draw(comparison)
    draw.text((18,12),'Right side / matched camera and scale',font=title,fill='#24343b')
    for x,folder,text in [(5,args.before,'R7 / rejected wrist'),(535,args.diagnostic,'R8 / neutral wrist')]:
        comparison.paste(panel(folder,'right'),(x,65))
        draw.text((x+10,41),text,font=label,fill='#24343b')
    draw.text((18,717),'Original grip and fingers retained. Diagnostic garment/shield visibility only.',font=small,fill='#51636b')
    comparison.save(args.out/'Crusader_Rest_Wrist_Before_After_R8B.png')
    published=[]
    for path in sorted(args.out.glob('*.png')):
        target=args.publish/path.name
        assert not target.exists(), 'Refuse overwrite: '+str(target)
        shutil.copy2(path,target)
        assert sha(target)==sha(path)
        published.append(dict(name=path.name,sha256=sha(path),dimensions=list(Image.open(path).size)))
    (args.out/'checks.json').write_text(json.dumps(dict(native_red_rgb=rgb.tolist(),
        palette_sha256=sha(args.palette),panels=checks,published=published),indent=2)+'\n')
    print(json.dumps(published),flush=True)


if __name__=='__main__':
    main()


