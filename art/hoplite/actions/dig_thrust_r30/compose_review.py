"""Compose native rendered frames; no changes to character or motion pixels."""
import argparse,hashlib,json,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

H=Path(__file__).resolve().parent;REPO=H.parents[3]
FONT=Path('C:/Windows/Fonts/arial.ttf')
def font(size):return ImageFont.truetype(str(FONT),size)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--render',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    if not out.is_relative_to((REPO/'art/hoplite/review/dig_thrust_r30').resolve()):raise ValueError('Only own review directory')
    m=json.loads((a.render/'render_manifest.json').read_text(encoding='utf-8'))
    views=m['views'];records=m['records'];size=m['size_px'];panel=400
    if [r['frame'] for r in records]!=m['frames'] or len(records)<3:
        raise ValueError('Complete declared native render coverage required')
    if records[0]['frame']!=1 or records[-1]['frame']!=73:
        raise ValueError('Both immutable source and buried finish must be rendered')
    titles={'right':'Side · shield hidden for arm review','front34':'Oblique · equipped','left':'Opposite side · equipped','front':'Front · equipped','game':'Game angle · equipped'}
    composed=[]
    for r in records:
        canvas=Image.new('RGB',(panel*len(views),panel+94),'#eeebe4');draw=ImageDraw.Draw(canvas)
        draw.text((16,12),'Backswing → ground contact → buried shove',font=font(23),fill='#272724')
        draw.text((16,44),'Single stroke preview · replay resets after the pause',font=font(16),fill='#64635d')
        for i,v in enumerate(views):
            src=a.render/r['views'][v]['image']
            if sha(src)!=r['views'][v]['sha256']:raise ValueError('Native render bytes changed')
            with Image.open(src) as image:canvas.paste(image.convert('RGB').resize((panel,panel),Image.Resampling.LANCZOS),(i*panel,88))
            draw.text((i*panel+12,70),titles.get(v,v),font=font(14),fill='#373731')
        draw.text((canvas.width-228,43),f"{r['t']:.2f}s · {r['phase']}",font=font(16),fill='#373731')
        composed.append(canvas)
    # Preserve the native sampled interval in GIF centiseconds. Holds occur
    # only in the review; the reset is not an authored recovery or dig loop.
    intervals=[]
    for i,r in enumerate(records[:-1]):
        intervals.append(round(records[i+1]['t']*100)*10-round(r['t']*100)*10)
    intervals.append(850);intervals[0]+=500
    gif=out/'connected_thrust_three_angles.gif'
    composed[0].save(gif,save_all=True,append_images=composed[1:],duration=intervals,loop=0,disposal=2,optimize=False)
    files=[gif]
    for v in views:
        cell=240;cols=6;rows=math.ceil(len(records)/cols)
        sheet=Image.new('RGB',(cols*cell,54+rows*(cell+24)),'#eeebe4');dr=ImageDraw.Draw(sheet)
        dr.text((12,12),titles.get(v,v)+' · all rendered frames',font=font(22),fill='#272724')
        for i,r in enumerate(records):
            x=(i%cols)*cell;y=54+(i//cols)*(cell+24)
            with Image.open(a.render/r['views'][v]['image']) as im:sheet.paste(im.convert('RGB').resize((cell,cell),Image.Resampling.LANCZOS),(x,y))
            dr.text((x+8,y+cell+3),f"f{r['frame']} · {r['t']:.2f}s",font=font(15),fill='#373731')
        p=out/(v+'_all_frames.png');sheet.save(p);files.append(p)
    chosen=[1,9,19,29,39,49,53,55,61,67,73]
    for v in views:
        frames={r['frame']:r for r in records};rr=[frames[f] for f in chosen if f in frames]
        cell=400;cols=4;rows=math.ceil(len(rr)/cols)
        sheet=Image.new('RGB',(cols*cell,54+rows*(cell+24)),'#eeebe4');dr=ImageDraw.Draw(sheet)
        dr.text((12,12),titles.get(v,v)+' · approach and entry detail',font=font(22),fill='#272724')
        for i,r in enumerate(rr):
            x=(i%cols)*cell;y=54+(i//cols)*(cell+24)
            with Image.open(a.render/r['views'][v]['image']) as im:sheet.paste(im.convert('RGB').resize((cell,cell),Image.Resampling.LANCZOS),(x,y))
            dr.text((x+8,y+cell+3),f"f{r['frame']} · {r['t']:.2f}s · {r['phase']}",font=font(15),fill='#373731')
        p=out/(v+'_phase_detail.png');sheet.save(p);files.append(p)
    receipt={'schema':'hoplite_thrust_review_composite/1','native_render_manifest':a.render.resolve().relative_to(REPO).as_posix(),
        'native_render_manifest_sha256':sha(a.render/'render_manifest.json'),'native_scene_sha256':m['source_sha256'],
        'fps_native':m['fps'],'rendered_frames':[r['frame'] for r in records],'views':views,
        'gif_duration_ms':intervals,'review_holds_ms':{'source':500,'finish':850},
        'review_only_reset':True,'motion_scope':'Approach and soil entry only; no recovery, toss or approved loop.',
        'files':[{'path':p.relative_to(REPO).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size} for p in files]}
    (out/'composite_manifest.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'gif':str(gif),'native_frames':len(records),'views':views,'bytes':gif.stat().st_size}))
if __name__=='__main__':main()
