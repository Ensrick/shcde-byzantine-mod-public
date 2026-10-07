"""Assemble rendered R25 media, without generating or changing a Blender scene.

python assemble_review.py --input out/review --out out/review_media
Optional: --contact-frames 1,28,33,41,62,70 --views front34,right,game
"""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

H = Path(__file__).resolve().parent
BG = (219,217,209)
LABEL = 30


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def font(size):
    for p in [Path('C:/Windows/Fonts/arial.ttf'),Path('C:/Windows/Fonts/segoeui.ttf')]:
        if p.is_file(): return ImageFont.truetype(str(p),size)
    return ImageFont.load_default(size=size)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=H/'out/review')
    p.add_argument('--out',type=Path,default=H/'out/review_media')
    p.add_argument('--views',default='front34,right,game')
    p.add_argument('--width',type=int,default=384)
    p.add_argument('--fps',type=float,default=15)
    p.add_argument('--contact-frames',help='Comma list; absent chooses representative rendered phases')
    p.add_argument('--hand-view',default='front34')
    p.add_argument('--skip-hand-strips',action='store_true')
    a=p.parse_args()
    if a.width < 64 or a.fps <= 0: raise ValueError('Width and fps must be positive')
    inp,out=a.input.resolve(),a.out.resolve(); out.mkdir(parents=True,exist_ok=True)
    manifest_path=inp/'render_manifest.json'; m=json.loads(manifest_path.read_text())
    views=a.views.split(','); records=m['records']
    if any(v not in m['views'] for v in views): raise ValueError('Requested view was not rendered')
    if not records: raise ValueError('No rendered records')
    cycle_path=H/'cycle.json'
    if sha(cycle_path)!=m['cycle_sha256']: raise ValueError('Cycle changed after rendering; phase selection refused')
    rendered_frames=[r['frame'] for r in records]
    if len(set(rendered_frames)) != len(records): raise ValueError('Duplicate rendered frame records')
    if rendered_frames!=m['frames']: raise ValueError('Render is incomplete or its frame order changed')
    for r in records:
        for v in views:
            path=inp/r['views'][v]['image']
            if not path.is_file() or sha(path)!=r['views'][v]['sha256']:
                raise ValueError('Missing or stale source image: '+str(path))
    typeface=font(17); small=font(14)

    def load(r,v,width):
        with Image.open(inp/r['views'][v]['image']) as im:
            return im.convert('RGB').resize((width,width),Image.Resampling.LANCZOS)

    def row_image(r,width):
        im=Image.new('RGB',(width*len(views),width+LABEL),BG); d=ImageDraw.Draw(im)
        for col,v in enumerate(views):
            im.paste(load(r,v,width),(col*width,LABEL))
            view_label=m.get('view_labels',{}).get(v,v)
            d.text((col*width+8,6),f"{view_label} | {r['phase']} | {r['t']:.2f}s",fill=(28,28,28),font=typeface)
        return im

    frames=[row_image(r,a.width) for r in records]
    # One shared palette prevents per-frame quantization from changing team hues.
    thumb_w=192; thumb_h=max(1,round(frames[0].height*thumb_w/frames[0].width))
    atlas=Image.new('RGB',(thumb_w,thumb_h*len(frames)))
    for i,im in enumerate(frames): atlas.paste(im.resize((thumb_w,thumb_h),Image.Resampling.BILINEAR),(0,i*thumb_h))
    palette=atlas.quantize(colors=256,method=Image.Quantize.MEDIANCUT)
    gif_frames=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames]
    gif=out/'dig_thrust_r25_multiview.gif'
    # GIF uses 10ms ticks. Quantize cumulative boundaries, then difference,
    # so a 15fps loop stays three seconds instead of truncating to 2.7 seconds.
    boundaries=[r['t']-records[0]['t'] for r in records]
    cycle=json.loads(cycle_path.read_text())
    # The last sample can be closer than one sampling interval to the exact
    # source-loop endpoint. Preserve the authored duration rather than adding
    # a whole extra interval (2.70s would otherwise become 2.73s).
    boundaries.append(min(boundaries[-1]+1/a.fps,
                          cycle['duration']-records[0]['t']))
    ticks=[round(t*100) for t in boundaries]
    durations=[10*(ticks[i+1]-ticks[i]) for i in range(len(records))]
    if any(dt<10 for dt in durations): raise ValueError('GIF sampling exceeds its 10ms precision')
    gif_frames[0].save(gif,save_all=True,append_images=gif_frames[1:],duration=durations,loop=0,disposal=2,optimize=False)
    with Image.open(gif) as saved:
        decoded_ms=0
        for i in range(saved.n_frames):
            saved.seek(i);decoded_ms+=saved.info['duration']
    if decoded_ms!=sum(durations): raise ValueError('Saved GIF changed the intended loop duration')

    if a.contact_frames:
        selected=[]
        for f in map(int,a.contact_frames.split(',')):
            r=min(records,key=lambda r:abs(r['frame']-f))
            if r not in selected: selected.append(r)
    else:
        # Pick the first sample at/after each named phase knot. A nearest earlier
        # sample would still carry the previous phase label (e.g. primed/prepare).
        cycle=json.loads(cycle_path.read_text())
        phases=list(dict.fromkeys(k['phase'] for k in cycle['knots']))
        selected=[]
        for phase in phases:
            knot=next((k for k in cycle['knots'] if k['phase']==phase),None)
            if knot is not None:
                r=next((r for r in records if r['t']>=knot['t']-1e-8),records[-1])
                if r not in selected: selected.append(r)
    contact_width=min(a.width,280)
    sheet=Image.new('RGB',(contact_width*len(views),(contact_width+LABEL)*len(selected)),BG)
    for i,r in enumerate(selected): sheet.paste(row_image(r,contact_width),(0,i*(contact_width+LABEL)))
    sheetpath=out/'dig_thrust_r25_phases.png'; sheet.save(sheetpath)
    media={'multiview_gif':str(gif),'phase_sheet':str(sheetpath)}

    if not a.skip_hand_strips:
        if a.hand_view not in m['views']: raise ValueError('Hand view was not rendered')
        # These crops magnify the rendered fingers; they do not provide unseen contacts.
        width=192; cell_h=width+LABEL
        strips=Image.new('RGB',(width*2,cell_h*len(selected)),BG); d=ImageDraw.Draw(strips)
        for row,r in enumerate(selected):
            v=a.hand_view
            with Image.open(inp/r['views'][v]['image']) as raw:
                raw=raw.convert('RGB')
                for col,s in enumerate('lr'):
                    x,y=r['views'][v]['hand_crop_centres_px'][s]
                    radius=42
                    crop=raw.crop((round(x-radius),round(y-radius),round(x+radius),round(y+radius)))
                    crop=crop.resize((width,width),Image.Resampling.LANCZOS)
                    ox,oy=col*width,row*cell_h
                    strips.paste(crop,(ox,oy+LABEL))
                    d.text((ox+5,oy+7),f"{s.upper()} | {r['phase']} | {r['t']:.2f}s",fill=(28,28,28),font=small)
        handpath=out/'dig_thrust_r25_hand_strips.png'; strips.save(handpath)
        media['hand_strips']=str(handpath)
    receipt={
        'candidate_scene_sha256':m['source_sha256'],'render_manifest':str(manifest_path),
        'render_manifest_sha256':sha(manifest_path),'assembly_script_sha256':sha(__file__),
        'frames':rendered_frames,'contact_frames':[r['frame'] for r in selected],
        'gif_duration_ms':decoded_ms,'gif_frame_durations_ms':durations,
        'views':views,'media':{k:{'path':v,'sha256':sha(v),'bytes':Path(v).stat().st_size} for k,v in media.items()},
        'author_approved':False,'scope':'Rendered review media only; no gameplay or animation quality verdict.',
        'limitations':['Hand strips are crops of the production view, so occluded fingers remain occluded.','Selected-frame previews do not cover skipped timeline frames.'],
    }
    (out/'media_manifest.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps(receipt['media'],indent=2))


if __name__=='__main__': main()
