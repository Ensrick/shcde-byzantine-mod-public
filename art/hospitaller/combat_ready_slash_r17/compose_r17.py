"""Actual native tint, charcoal review and decoded full-chronology verification."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--raw',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--publish',type=Path)
    p.add_argument('--proof-only',action='store_true')
    a = p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    r = json.loads((a.raw/'render.json').read_text())
    palette = ART/'sentinel/review/team_palette_r64/native_palette.json'
    assert sha(palette) == 'b75f8ed4d0b9e99d7efbf002212c967abe9511d6e365487d647ff78fb7c55321'
    rgb = np.array(json.loads(palette.read_text())['colours'][1]['rgb'])
    w,h = r['dimensions']
    panels, checks = {},[]
    for state in r['states']:
        for view in r['views']:
            for i,f in enumerate(r['frames']):
                paths = [a.raw/f'{stage}_{state}_{view}_{i:03d}.png' for stage in ('neutral','mask')]
                neutral,mask = [np.array(Image.open(x).convert('RGBA')) for x in paths]
                assert np.array_equal(neutral[:,:,3],mask[:,:,3]), 'Mask alpha drift'
                y,x = np.where(neutral[:,:,3]>0)
                assert len(x)>500, 'Blank render'
                margin = int(min(x.min(),y.min(),w-1-x.max(),h-1-y.max()))
                assert margin>=4, ('Crop',state,view,f,margin)
                amount = mask[:,:,:1]/255
                neutral[:,:,:3] = np.rint(neutral[:,:,:3]*(1-amount+amount*rgb)).clip(0,255).astype('uint8')
                panel = Image.new('RGBA',(w,h),(36,40,42,255))
                panel.alpha_composite(Image.fromarray(neutral))
                panels[state,view,i] = panel.convert('RGB')
                checks.append(dict(state=state,view=view,frame=f,margin=margin,
                    pixels=len(x),hashes={path.name:sha(path) for path in paths}))
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
    small = ImageFont.truetype('C:/Windows/Fonts/arial.ttf',13)
    outputs=[]
    for state in r['states']:
        # Six fixed angles, three columns. Smaller sources use their actual count.
        columns = min(3,len(r['views']))
        rows = (len(r['views'])+columns-1)//columns
        frames=[]
        for i,f in enumerate(r['frames']):
            canvas=Image.new('RGB',(w*columns,(h+22)*rows+48),(22,25,27))
            draw=ImageDraw.Draw(canvas)
            label = 'cloak + mantle' if state=='clothed' else 'without cloak + mantle'
            draw.text((10,7),'Sword + shield R17 | '+label,font=font,fill='#eceff0')
            draw.text((10,27),f'{(f-121)/30:.2f}s | source preview timing',font=small,fill='#bac2c6')
            for j,view in enumerate(r['views']):
                x,y=(j%columns)*w,48+(j//columns)*(h+22)
                draw.text((x+8,y+3),view,font=small,fill='#eceff0')
                canvas.paste(panels[state,view,i],(x,y+22))
            frames.append(canvas)
        # Every source phase is on a sheet, including fast cut and recovery joins.
        for start in range(0,len(frames),12):
            tw=600
            th=round(frames[0].height*tw/frames[0].width)
            sheet=Image.new('RGB',(tw*3,th*4),(22,25,27))
            for j,frame in enumerate(frames[start:start+12]):
                sheet.paste(frame.resize((tw,th),Image.Resampling.LANCZOS),((j%3)*tw,(j//3)*th))
            sheet.save(a.out/f'{state}_chronology_{start//12:02d}.jpg',quality=94)
        if a.proof_only:
            continue
        timestamps=[round(1000*(f-r['frames'][0])/r['fps']/10)*10 for f in r['frames']]
        delays=[b-f for f,b in zip(timestamps,timestamps[1:])]+[100]
        swatch=Image.new('RGB',(frames[0].width,frames[0].height*len(frames[::5])))
        for i,frame in enumerate(frames[::5]):
            swatch.paste(frame,(0,i*frame.height))
        pal=swatch.quantize(colors=256,method=Image.Quantize.MEDIANCUT)
        qs=[frame.quantize(palette=pal,dither=Image.Dither.NONE) for frame in frames]
        path=a.out/f'Crusader_Combat_Ready_Slash_R17_{state}.gif'
        qs[0].save(path,save_all=True,append_images=qs[1:],duration=delays,loop=0,disposal=1,optimize=False)
        actual=[]
        decoded=[]
        with Image.open(path) as gif:
            for i in range(gif.n_frames):
                gif.seek(i)
                actual.append(gif.info['duration'])
                decoded.append(gif.convert('RGB').copy())
        assert sum(actual)==sum(delays)
        cursor=0
        for q,t in zip(qs,timestamps):
            while cursor+1<len(actual) and sum(actual[:cursor+1])<=t:
                cursor+=1
            assert np.array_equal(np.array(q.convert('RGB')),np.array(decoded[cursor]))
        assert path.stat().st_size<5*1024*1024
        if a.publish:
            a.publish.mkdir(parents=True,exist_ok=True)
            dest=a.publish/path.name
            assert not dest.exists(), 'Do not overwrite an older review'
            shutil.copy2(path,dest)
            assert sha(dest)==sha(path)
        outputs.append(dict(path=str(path),published=str(dest) if a.publish else None,
            sha256=sha(path),bytes=path.stat().st_size,encoded_frames=len(actual),
            duration_ms=sum(actual),decoded_pixels_verified=True))
    (a.out/'media.json').write_text(json.dumps(dict(candidate_sha256=r['candidate_sha256'],
        palette_sha256=sha(palette),rgb=list(rgb),background=[36,40,42],render_checks=checks,
        outputs=outputs,author_approval='pending'),indent=2)+'\n')
    print('NATIVE CHARCOAL MEDIA VERIFIED',len(checks),len(outputs))


if __name__=='__main__':
    main()
