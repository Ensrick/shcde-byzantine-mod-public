"""Native RGB paired full-action previews, decoded chronology and readback."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter

HERE=Path(__file__).resolve().parent
ART=HERE.parents[1]


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--raw',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--publish',type=Path)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    r=json.loads((a.raw/'render.json').read_text())
    palette_path=ART/'sentinel/review/team_palette_r64/native_palette.json'
    rgb=np.array(json.loads(palette_path.read_text())['colours'][1]['rgb'])
    w,h=r['dimensions']
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17)
    small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',14)
    panels,checks={},[]
    helmet_records={}
    region_path=a.raw/'helmet_regions.json'
    if region_path.exists():
        helmet_records={(v['state'],v['view'],v['index']):v for v in json.loads(region_path.read_text())}
    for state in r['states']:
        for view in r['views']:
            for index,frame in enumerate(r['frames']):
                files=[a.raw/f'{stage}_{state}_{view}_{index:03d}.png' for stage in ('neutral','mask')]
                neutral,mask=[np.array(Image.open(file).convert('RGBA')) for file in files]
                assert np.array_equal(neutral[:,:,3],mask[:,:,3]),'Mask silhouette drift'
                y,x=np.where(neutral[:,:,3]>0)
                assert len(x)>700,'Blank geometry'
                margin=int(min(x.min(),y.min(),w-1-x.max(),h-1-y.max()))
                assert margin>=5,(state,view,frame,margin)
                helmet=None
                if helmet_records:
                    region=Image.new('L',(w,h))
                    draw=ImageDraw.Draw(region)
                    for polygon in helmet_records[state,view,index]['polygons']:
                        draw.polygon([tuple(point) for point in polygon],fill=255)
                    inside=np.array(region.filter(ImageFilter.MinFilter(3)))>0
                    inside &= neutral[:,:,3]>250
                    assert inside.sum()>40,'Empty projected actual helmet interior'
                    brightness=neutral[:,:,:3][inside].mean(axis=1)
                    helmet=dict(pixels=int(inside.sum()),mean=float(brightness.mean()),
                                black_fraction=float((brightness<12).mean()))
                    assert helmet['mean']>35 and helmet['black_fraction']<.5,('Dark helmet regression',state,view,frame,helmet)
                amount=mask[:,:,:1]/255
                neutral[:,:,:3]=np.rint(neutral[:,:,:3]*(1-amount+amount*rgb)).clip(0,255).astype('uint8')
                image=Image.new('RGBA',(w,h),(216,224,227,255))
                image.alpha_composite(Image.fromarray(neutral))
                panels[state,view,index]=image.convert('RGB')
                checks.append(dict(state=state,view=view,frame=frame,margin=margin,pixels=len(x),
                    neutral_sha256=sha(files[0]),mask_sha256=sha(files[1]),helmet=helmet))
    files=[]
    timestamps=[round(1000*(f-r['frames'][0])/r['fps']/10)*10 for f in r['frames']]
    durations=[b-f for f,b in zip(timestamps,timestamps[1:])]+[120]
    times=[sum(durations[:i]) for i in range(len(durations))]

    def encode(name,frames):
        sample=Image.new('RGB',(frames[0].width,frames[0].height*len(frames[::8])))
        for i,frame in enumerate(frames[::8]):
            sample.paste(frame,(0,i*frame.height))
        pal=sample.quantize(colors=256,method=Image.Quantize.MEDIANCUT)
        quantized=[frame.quantize(palette=pal,dither=Image.Dither.NONE) for frame in frames]
        path=a.out/name
        quantized[0].save(path,save_all=True,append_images=quantized[1:],duration=durations,loop=0,
                          disposal=1,optimize=False)
        gif=Image.open(path)
        actual_delays=[]
        decoded=[]
        for i in range(gif.n_frames):
            gif.seek(i)
            actual_delays.append(gif.info['duration'])
            decoded.append(gif.convert('RGB').copy())
        assert sum(actual_delays)==sum(durations),'Encoded timing drift'
        # Pillow may coalesce identical held poses; compare pixels at every requested timestamp.
        cursor=0
        for expected,time in zip(quantized,times):
            while cursor+1<len(actual_delays) and sum(actual_delays[:cursor+1])<=time:
                cursor+=1
            assert np.array_equal(np.array(expected.convert('RGB')),np.array(decoded[cursor]))
        for page in range((len(decoded)+11)//12):
            tw=600
            th=round(decoded[0].height*tw/decoded[0].width)
            sheet=Image.new('RGB',(tw*3,(th+24)*4),(243,246,247))
            draw=ImageDraw.Draw(sheet)
            for j in range(12):
                index=page*12+j
                if index>=len(decoded):
                    break
                x,y=(j%3)*tw,(j//3)*(th+24)
                sheet.paste(decoded[index].resize((tw,th),Image.Resampling.LANCZOS),(x,y+24))
                draw.text((x+5,y+3),f'{sum(actual_delays[:index])/1000:.2f}s',font=small,fill='#24343b')
            sheet.save(a.out/f'{path.stem}_decoded_{page:02d}.jpg',quality=95)
        files.append(dict(path=str(path),sha256=sha(path),bytes=path.stat().st_size,
            encoded_frames=len(decoded),duration_ms=sum(actual_delays),decoded_pixels_verified=True))
        return frames

    for state in r['states']:
        frames=[]
        columns=(len(r['views'])+1)//2
        for index in range(len(r['frames'])):
            canvas=Image.new('RGB',(w*columns,(h+25)*2+65),(243,246,247))
            draw=ImageDraw.Draw(canvas)
            draw.text((12,10),'Slow sword inspection | '+('cloak + mantle' if state=='clothed' else 'without cloak + mantle'),font=font,fill='#24343b')
            for j,view in enumerate(r['views']):
                x,y=(j%columns)*w,42+(j//columns)*(h+25)
                canvas.paste(panels[state,view,index],(x,y+22))
                draw.text((x+10,y),view.title(),font=small,fill='#24343b')
            draw.text((12,canvas.height-20),f'{(r["frames"][index]-r["frames"][0])/r["fps"]:.2f}s / native red / proposed 3D action',font=small,fill='#51636b')
            frames.append(canvas)
        encode(f'Crusader_Sword_Inspection_R12_{state}.gif',frames)
        frames[len(frames)//2].save(a.out/f'Crusader_Sword_Inspection_R12_{state}.png')
    proof_indices=[0,len(r['frames'])//4,len(r['frames'])//2,len(r['frames'])*3//4,len(r['frames'])-1]
    proof=Image.new('RGB',(w*5,(h+35)*4+60),(243,246,247))
    draw=ImageDraw.Draw(proof)
    draw.text((12,12),'Matching cloak/mantle ON and OFF | front and right | full raise/look/lower',font=font,fill='#24343b')
    for row,(state,view) in enumerate((('clothed','front'),('bare','front'),('clothed','right'),('bare','right'))):
        for column,index in enumerate(proof_indices):
            x,y=column*w,55+row*(h+35)
            draw.text((x+8,y),f'{state} / {view} / {(r["frames"][index]-r["frames"][0])/30:.1f}s',font=small,fill='#24343b')
            proof.paste(panels[state,view,index],(x,y+25))
    proof_path=a.out/'Crusader_Sword_Inspection_R12_Paired.png'
    proof.save(proof_path)
    files.append(dict(path=str(proof_path),sha256=sha(proof_path),bytes=proof_path.stat().st_size))
    if a.publish:
        for file in files:
            destination=a.publish/Path(file['path']).name
            assert not destination.exists(),'Refuse existing publication'
            shutil.copy2(file['path'],destination)
            assert sha(destination)==file['sha256']
            file['published']=str(destination)
    report=dict(candidate_sha256=r['candidate_sha256'],rgb=rgb.tolist(),palette_sha256=sha(palette_path),
        panels=checks,files=files,frames=r['frames'],views=r['views'],states=r['states'],
        encoded_duration_ms=sum(durations),source_duration_ms=timestamps[-1],author_status='pending')
    (a.out/'media.json').write_text(json.dumps(report,indent=2)+'\n')
    print('MEDIA READY',json.dumps(files),flush=True)


if __name__=='__main__':
    main()
