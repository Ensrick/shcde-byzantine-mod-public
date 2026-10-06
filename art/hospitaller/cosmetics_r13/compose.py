"""Native team tint, matched comparisons and untouched 1x/nearest 4x proof."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'cosmetics_r12'))
from compose import tint


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    for name in ('candidate','baseline','palette','output','font'):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    assert sha(args.palette) == 'f25e3821ce5d867f9b103d2a6ca7069ebc021372779a51e88de37a1e42e31ba0'
    for folder in (args.candidate/'review',args.candidate/'native_before_final',args.candidate/'native_after'):
        tint(folder,json.loads(args.palette.read_text()))
    current = args.candidate/'review/tinted'
    before = args.baseline/'tinted'
    args.output.mkdir(parents=True,exist_ok=True)
    title = ImageFont.truetype(str(args.font),28)
    font = ImageFont.truetype(str(args.font),22)
    media = []

    def sheet(filename,heading,rows,size=(500,500)):
        w,h = size
        canvas = Image.new('RGBA',(len(rows[0])*w,60+len(rows)*(h+38)),(48,52,55,255))
        draw = ImageDraw.Draw(canvas)
        draw.text((15,12),heading,font=title,fill='white')
        for r,row in enumerate(rows):
            for c,(label,path) in enumerate(row):
                image = Image.open(path).convert('RGBA')
                image.thumbnail((w,h),Image.Resampling.LANCZOS)
                x,y = c*w,60+r*(h+38)
                canvas.alpha_composite(image,(x+(w-image.width)//2,y+(h-image.height)//2))
                draw.text((x+14,y+h+4),label,font=font,fill='white')
        path = args.output/filename
        assert not path.exists(),path
        canvas.convert('RGB').save(path)
        media.append(dict(filename=filename,sha256=sha(path),size=list(canvas.size)))

    sheet('Crusader_Helm_Trim_R13.png','Helm: gold to the base + actual eye rims | proposed',[
        [('Before',before/'red_gold_helm.png'),('Revised | same camera',current/'red_gold_helm.png'),
         ('Three-quarter',current/'red_gold_helm_quarter.png')],
        [('Front',current/'red_gold_helm_front.png'),('Side',current/'red_gold_helm_profile.png'),
         ('Back | steel unchanged',current/'red_gold_helm_back.png')]])
    sheet('Crusader_Bridle_Junctions_R13.png','No diamonds or hanging ornaments | four small round fittings',[
        [('Before | diamonds',before/'red_gold_neck.png'),('Revised | same camera',current/'red_gold_neck.png'),
         ('Opposite side',current/'red_gold_neck_other.png')],
        [('Front | neck clasps retained',current/'red_gold_neck_front.png'),('Steel option',current/'red_steel_neck.png'),
         ('Blue | same metal',current/'blue_gold_neck.png')]])
    sheet('Crusader_Mounted_Fittings_R13.png','Mounted context | riding pose + shield unchanged',[
        [('Red',current/'red_gold_mounted.png'),('Blue',current/'blue_gold_mounted.png')]],(680,680))

    baseline = args.candidate/'native_before_final/neutral_steel_native.png'
    candidate = args.candidate/'native_after/neutral_steel_native.png'
    a,b = [np.array(Image.open(p).convert('RGBA')) for p in (baseline,candidate)]
    assert np.array_equal(a,b),'Original steel must be identical at native density'
    glints = []
    for folder in ('native_before_final','native_after'):
        for finish in ('steel','gold'):
            path = args.candidate/folder/f'neutral_{finish}_native.png'
            image = np.array(Image.open(path).convert('RGBA'))
            visible = image[:,:,3] >= 250
            glints.append(dict(round=folder,finish=finish,opaque_pixels=int(visible.sum()),
                               near_white_pixels=int((visible & (image[:,:,:3]>=250).all(2)).sum()),
                               any_channel_at_250=int((visible & (image[:,:,:3]>=250).any(2)).sum()),
                               sha256=sha(path)))
    canvas = Image.new('RGBA',(1080,260),(48,52,55,255))
    draw = ImageDraw.Draw(canvas)
    draw.text((15,12),'57.37 pixels/metre | isolated helmet | 1x + 4x nearest',font=title,fill='white')
    for c,(label,folder,finish) in enumerate((('Before gold','native_before_final','gold'),
                                            ('Revised gold','native_after','gold'),
                                            ('Unchanged steel','native_after','steel'))):
        image = Image.open(args.candidate/folder/'tinted'/f'red_{finish}_native.png').convert('RGBA')
        bbox = image.getchannel('A').getbbox()
        assert bbox
        crop = image.crop(bbox)
        zoom = crop.resize((crop.width*4,crop.height*4),Image.Resampling.NEAREST)
        x = c*360
        canvas.alpha_composite(crop,(x+36,100))
        canvas.alpha_composite(zoom,(x+110,85))
        draw.text((x+15,220),label,font=font,fill='white')
    path = args.output/'Crusader_Helm_Native_R13.png'
    assert not path.exists()
    canvas.convert('RGB').save(path)
    media.append(dict(filename=path.name,sha256=sha(path),size=list(canvas.size)))
    report = dict(state='PROPOSED',palette_sha256=sha(args.palette),media=media,
                  native_pixels_per_metre=57.37,steel_native_max_pixel_error=0,
                  metal_pixel_counts=glints,
                  limits='Isolated static native-density proof, not a mounted atlas or in-game result')
    (args.candidate/'compose_receipt.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report),flush=True)


if __name__ == '__main__':
    main()
