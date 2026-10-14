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
    parser.add_argument('--animate',action='store_true')
    parser.add_argument('--audit-sheets',action='store_true')
    args=parser.parse_args()
    report=json.loads((args.render/'render.json').read_text())
    assert not report['live_physics']
    assert sha(args.palette)=='b75f8ed4d0b9e99d7efbf002212c967abe9511d6e365487d647ff78fb7c55321'
    # A failed input read must not strand an empty output directory.
    if args.out.exists():
        assert args.out.is_dir() and not any(args.out.iterdir()),'Refuse to overwrite existing media'
    else:
        args.out.mkdir(parents=True,exist_ok=False)
    rgb=np.array(json.loads(args.palette.read_text())['colours'][1]['rgb'])
    w,h=report['dimensions']
    font=ImageFont.truetype(str(args.font),20)
    paths=[]
    sequences={state:[] for state in report['states']}
    def panel(state,view,index):
        inputs=[args.render/f'{stage}_{state}_{view}_{index:03d}.png' for stage in ('neutral','mask')]
        neutral,mask=[np.array(Image.open(path).convert('RGBA')) for path in inputs]
        assert neutral.shape==(h,w,4) and np.array_equal(neutral[:,:,3],mask[:,:,3])
        assert np.count_nonzero(neutral[:,:,3])>1000
        amount=mask[:,:,:1]/255.
        neutral[:,:,:3]=np.rint(neutral[:,:,:3]*(1.-amount+amount*rgb)).clip(0,255).astype('uint8')
        result=Image.new('RGBA',(w,h),(36,40,42,255))
        result.alpha_composite(Image.fromarray(neutral))
        return result.convert('RGB')
    for index,phase in enumerate(report['frames']):
        canvas=Image.new('RGB',(w*len(report['views']),h+58),(36,40,42))
        draw=ImageDraw.Draw(canvas)
        draw.text((12,8),args.label+f' | source frame {phase:g}',font=font,fill='#eceff0')
        for column,view in enumerate(report['views']):
            canvas.paste(panel('clothed',view,index),(column*w,58))
            draw.text((column*w+12,34),view,font=font,fill='#eceff0')
        path=args.out/f'frame_{index:03d}.png'
        canvas.save(path)
        paths.append(dict(path=str(path),sha256=sha(path),source_phase=phase))
        if args.animate:
            sequences['clothed'].append(canvas)
            for state in report['states']:
                if state=='clothed':
                    continue
                other=Image.new('RGB',canvas.size,(36,40,42))
                d=ImageDraw.Draw(other)
                d.text((12,8),args.label+f' | {state} | frame {phase:g}',font=font,fill='#eceff0')
                for column,view in enumerate(report['views']):
                    other.paste(panel(state,view,index),(column*w,58))
                    d.text((column*w+12,34),view,font=font,fill='#eceff0')
                sequences[state].append(other)
    audit_sheets=[]
    if args.audit_sheets:
        for view_at,view in enumerate(report['views']):
            for begin in range(0,len(paths),9):
                sheet=Image.new('RGB',(w*3,(h+28)*3),(36,40,42))
                d=ImageDraw.Draw(sheet)
                for cell,index in enumerate(range(begin,min(begin+9,len(paths)))):
                    x,y=(cell%3)*w,(cell//3)*(h+28)
                    source=Image.open(paths[index]['path'])
                    sheet.paste(source.crop((view_at*w,58,(view_at+1)*w,h+58)),(x,y+28))
                    d.text((x+8,y+3),f'{view} frame {report["frames"][index]:g}',font=font,fill='#eceff0')
                path=args.out/f'audit_{view}_{begin//9:02d}.png'
                sheet.save(path)
                audit_sheets.append(dict(path=str(path),sha256=sha(path),view=view,
                                         source_frames=report['frames'][begin:begin+9]))
    animations=[]
    if args.animate:
        frames=np.array(report['frames'])
        assert len(frames)>1 and np.allclose(np.diff(frames),frames[1]-frames[0])
        sample_seconds=(frames[1]-frames[0])/report['fps']
        ticks=np.rint(np.arange(len(frames)+1)*sample_seconds*100).astype(int)*10
        durations=np.diff(ticks).tolist()
        assert min(durations)>0,'GIF timing resolution cannot represent this frame rate'
        # Fixed global palette avoids per-frame quantization flicker.
        palette=Image.new('RGB',(canvas.width,canvas.height*5))
        for row,at in enumerate(np.linspace(0,len(frames)-1,5,dtype=int)):
            palette.paste(sequences['clothed'][at],(0,row*canvas.height))
        palette=palette.quantize(colors=256)
        for state,sequence in sequences.items():
            images=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in sequence]
            path=args.out/f'run_{state}.gif'
            images[0].save(path,save_all=True,append_images=images[1:],duration=durations,loop=0,disposal=2,optimize=False)
            with Image.open(path) as decoded:
                assert decoded.n_frames==len(frames)
                decoded_durations=[]
                for at in range(decoded.n_frames):
                    decoded.seek(at)
                    decoded_durations.append(decoded.info['duration'])
                assert decoded_durations==durations
            animations.append(dict(path=str(path),sha256=sha(path),state=state,frames=len(frames),
                frame_durations_ms=durations,source_motion_duration_seconds=float((frames[-1]-frames[0])/report['fps']),
                playback_duration_seconds=sum(durations)/1000.,
                endpoint_hold_seconds=durations[-1]/1000.,global_palette=True))
    (args.out/'media.json').write_text(json.dumps(dict(candidate_sha256=report['candidate_sha256'],
        label=args.label,outputs=paths,animations=animations,audit_sheets=audit_sheets,palette_sha256=sha(args.palette),
        author_accepted=False),indent=2)+'\n')


if __name__=='__main__':
    main()
