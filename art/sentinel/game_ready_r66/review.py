"""Offline finished-sprite proof sheets using the game's inspected team shader."""
import argparse,json,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True)
    args=ap.parse_args();root=args.root
    palette=json.loads((HERE.parent/'review/team_palette_r64/native_palette.json').read_text())
    red=next(c['rgb'] for c in palette['colours'] if c['index']==1)
    files=list(sorted((root/'finished').glob('*/frames.json')))
    sheet=Image.new('RGB',(1150,math.ceil(len(files)/4)*330),(42,45,48))
    d=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17)
    for i,path in enumerate(files):
        m=json.loads(path.read_text());x=(i%4)*285;y=(i//4)*330
        d.text((x+8,y+7),path.parent.name,font=font,fill='white')
        rec=m['frames'][len(m['frames'])//2]
        c=np.array(Image.open(path.parent/rec['image']).convert('RGBA'))
        mask=np.array(Image.open(path.parent/rec['mask']).convert('RGBA'))
        a=mask[:,:,:1]/255
        c[:,:,:3]=np.rint(c[:,:,:3]*((1-a)+a*np.array(red))).clip(0,255).astype(np.uint8)
        img=Image.fromarray(c);box=img.getchannel('A').getbbox();img=img.crop(box)
        sheet.paste(img,(x+12,y+45),img)
        large=img.resize((img.width*2,img.height*2),Image.Resampling.NEAREST)
        sheet.paste(large,(x+112,y+45),large)
    target=root/'native_sprite_proof.jpg';sheet.save(target,quality=96)
    print(target)
if __name__=='__main__':main()
