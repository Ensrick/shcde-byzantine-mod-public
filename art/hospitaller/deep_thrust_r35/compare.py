"""Same-camera native RGB comparison, with a fixed crop shared by both actions."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image,ImageDraw,ImageFont

OLD=Path('D:/SHCDE_Art_Review/hospitaller-body-thrust-r34-20261015')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--render',type=Path,required=True)
    parser.add_argument('--media',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    current=json.loads(args.media.read_text())
    previous=json.loads((OLD/'body_c_proof_wide/media.json').read_text())
    report=json.loads((args.render/'render.json').read_text())
    old_report=json.loads((OLD/'body_c_render_wide/render.json').read_text())
    assert report['dimensions']==old_report['dimensions']==[400,480]
    assert report['ortho_scale']==old_report['ortho_scale']==11.2
    assert report['frames']==old_report['frames'] and len(report['frames'])==37
    bounds=[]
    for root in (args.render,OLD/'body_c_render_wide'):
        for path in sorted(root.glob('neutral_bare_right_*.png')):
            with Image.open(path) as image:
                bounds.append(image.getchannel('A').getbbox())
    assert len(bounds)==74 and all(bounds)
    box=(max(0,min(b[0] for b in bounds)-18),max(0,min(b[1] for b in bounds)-18),
        min(400,max(b[2] for b in bounds)+18),min(480,max(b[3] for b in bounds)+18))
    w,h=box[2]-box[0],box[3]-box[1]
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
    frames=[]
    evidence=[]
    for old,new in zip(previous['outputs'],current['outputs']):
        assert sha(old['path'])==old['sha256'] and sha(new['path'])==new['sha256']
        canvas=Image.new('RGB',(w*2,h+68),(35,40,40))
        draw=ImageDraw.Draw(canvas)
        for column,item,label in ((0,old,'Previous: short draw-back'),(1,new,'Revised: level blade')):
            with Image.open(item['path']) as source:
                panel=source.crop((400,58,800,538)).crop(box)
                canvas.paste(panel,(column*w,58))
            draw.text((column*w+10,12),label,font=font,fill='white')
            draw.text((column*w+10,35),f"Frame {new['source_phase']:g}",font=font,fill=(190,196,196))
        frames.append(canvas)
        evidence.append(dict(old=old['sha256'],new=new['sha256']))
    animation=current['animations'][0]
    target=args.out/'windup_comparison.gif'
    frames[0].save(target,save_all=True,append_images=frames[1:],duration=animation['frame_durations_ms'],loop=0,disposal=2,optimize=False)
    with Image.open(target) as gif:
        assert gif.n_frames==37
        durations=[]
        for i in range(gif.n_frames):
            gif.seek(i)
            durations.append(gif.info['duration'])
        assert durations==animation['frame_durations_ms']
    frames[11].save(args.out/'near_chamber_comparison.png')
    result=dict(candidate_sha256=current['candidate_sha256'],rejected_sha256=previous['candidate_sha256'],
        view='right',same_native_camera=True,fixed_shared_crop=box,frames=37,frame_durations_ms=durations,
        path=str(target),sha256=sha(target),source_rgb_evidence=evidence,
        scope='Only fixed crop/layout/labels applied to hash-verified native RGB composites; no pose edits, per-frame recentering, timing shifts or repaint.')
    (args.out/'comparison.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    main()
