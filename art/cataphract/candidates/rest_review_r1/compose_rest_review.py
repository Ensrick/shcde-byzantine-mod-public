"""Package the current Cataphract rest snapshot without editing its art."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
REPO=Path(__file__).resolve().parents[4]
OUT=REPO/'art/cataphract/review/rest_idle_r1'
ORDER=(3,2,1,0,7,6,5,4)
BG=(43,45,49,255)
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)


def tile(fam,phase,facing,size=480):
    path=OUT/'frames'/fam/f'{phase:02d}_f{facing}.png'
    with Image.open(path) as src:
        im=src.convert('RGBA');assert im.size==(480,480)
        box=im.getchannel('A').getbbox();assert box and box[0]>0 and box[1]>0 and box[2]<480 and box[3]<480,(path,box)
        bg=Image.new('RGBA',im.size,BG);bg.alpha_composite(im)
        image=bg.convert('RGB').resize((size,size),Image.Resampling.LANCZOS)
    result=Image.new('RGB',(size,size+32),BG[:3]);result.paste(image,(0,0))
    return result


def main():
    report=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'))
    assert report['phases']==list(range(1,13))
    outputs={}
    for fam,name in report['families'].items():
        frames=[]
        for phase in report['phases']:
            sheet=Image.new('RGB',(1920,1024),BG[:3])
            for k,facing in enumerate(ORDER):
                t=tile(fam,phase,facing);d=ImageDraw.Draw(t);d.text((10,484),report['cameras'][str(facing)]['label'],font=FONT,fill='white')
                sheet.paste(t,((k%4)*480,(k//4)*512))
            frames.append(sheet)
        still=OUT/f'cataphract_rest_{name}_all_angles_r1.jpg';frames[0].save(still,quality=95)
        gif=OUT/f'cataphract_rest_{name}_all_angles_r1.gif'
        frames[0].save(gif,save_all=True,append_images=frames[1:],duration=150,loop=0,optimize=False,disposal=2)
        with Image.open(gif) as src:
            total=0
            for i in range(src.n_frames):src.seek(i);total+=src.info['duration']
            assert total==1800
        outputs[gif.name]={'sha256':hashlib.sha256(gif.read_bytes()).hexdigest(),'bytes':gif.stat().st_size,'cycle_ms':total}
        # Original resolution single views for closer inspection.
        for facing in ORDER:
            path=OUT/f'cataphract_rest_{name}_f{facing}_r1.gif'
            imgs=[tile(fam,p,facing,480) for p in range(1,13)]
            imgs[0].save(path,save_all=True,append_images=imgs[1:],duration=150,loop=0,optimize=False,disposal=2)
        print(name,gif.stat().st_size)
    receipt={'source_manifest_sha256':hashlib.sha256((OUT/'manifest.json').read_bytes()).hexdigest(),
             'compose_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             'outputs':outputs,'all_input_frames':192,'fit_and_timing_checks':'nonempty alpha, no frame-edge clipping; 1.8 s per loop','author_review':'pending'}
    (OUT/'review_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')

if __name__=='__main__':main()
