"""Exact same-camera before/after layout; no sprite/model pixel edits."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
O=Path(__file__).resolve().parent;R=O.parents[3]
P=R/'art/border_rider/review/spear_movement_transition_r142'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
BG=(139,139,139)
FONT=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)

def img(path):
    s=Image.open(path).convert('RGBA');d=Image.new('RGBA',s.size,BG+(255,));d.alpha_composite(s);return d.convert('RGB')

def gif(path,frames,durations):
    swatches=Image.new('RGB',(256*8,128*((len(frames)+7)//8)),BG)
    for i,im in enumerate(frames):swatches.paste(im.resize((256,128),Image.Resampling.LANCZOS),((i%8)*256,(i//8)*128))
    pal=swatches.quantize(colors=256,method=Image.Quantize.MEDIANCUT)
    output=[im.quantize(palette=pal,dither=Image.Dither.NONE) for im in frames]
    output[0].save(path,save_all=True,append_images=output[1:],duration=durations,loop=0,optimize=False,disposal=2)
    with Image.open(path) as saved:
        clocks=[];total=0
        for i in range(saved.n_frames):saved.seek(i);clocks.append(total);total+=saved.info['duration']
        assert total==sum(durations)
        picks=[0,18,28,42,48,54,60,66,72,78,84,90,98,108,114,144]
        phases=list(range(0,145,2))
        sheet=Image.new('RGB',(400*8,250*2),BG)
        for k,p in enumerate(picks):
            time=sum(durations[:phases.index(p)]);j=max(i for i,t in enumerate(clocks) if t<=time)
            saved.seek(j);panel=saved.convert('RGB').resize((400,237),Image.Resampling.LANCZOS)
            sheet.paste(panel,((k%8)*400,(k//8)*250+13));ImageDraw.Draw(sheet).text(((k%8)*400+3,(k//8)*250),f'{p/30:.2f}s',font=FONT,fill=(20,20,20))
        decoded=path.with_name(path.stem+'_decoded.jpg');sheet.save(decoded,quality=94)
    return {'file':path.name,'sha256':sha(path),'source_frames':len(frames),'decoded_frames':len(clocks),'duration_s':total/1000,'decoded_sheet':decoded.name,'decoded_sha256':sha(decoded)}

def main():
    new=json.loads((O/'full_render_manifest.json').read_text(encoding='utf-8'))
    old=json.loads((P/'entry_gallop_stop_full_render_manifest.json').read_text(encoding='utf-8'))
    assert sha(P/'entry_gallop_stop_full_render_manifest.json')==new['baseline_manifest_sha256']
    for key in ('views','target','orthographic_scale','resolution','lighting','samples'):assert new[key]==old[key]
    before={(r['view'],r['phase']):r for r in old['frames']};after={(r['view'],r['phase']):r for r in new['frames']}
    phases=list(range(0,145,2));views=list(new['views']);cache={}
    for d,folder,tag in ((before,P,'before'),(after,O,'after')):
        for key,row in d.items():
            path=folder/row['file'];assert sha(path)==row['sha256'];cache[(tag,*key)]=img(path)
    labels={'quarter':'Front quarter','spear_side':'Spear side','game':'Game view'}
    duration=[(60,70,70)[i%3] for i in range(len(phases))];duration[-1]=500
    outputs=[]
    for view in views:
        frames=[]
        for p in phases:
            panel=Image.new('RGB',(1200,712),BG);draw=ImageDraw.Draw(panel)
            for x,tag in enumerate(('before','after')):
                panel.paste(cache[(tag,view,p)],(x*600,32));draw.text((x*600+12,5),f'{tag.capitalize()} — {labels[view]}',font=FONT,fill=(20,20,20))
            frames.append(panel)
        outputs.append(gif(O/(view+'_before_after.gif'),frames,duration))
    # Full equipped action in three angles; the before/after GIFs carry the
    # direct motion comparison. A closer crop only enlarges the same render.
    frames=[];close=[]
    for p in phases:
        panel=Image.new('RGB',(1800,712),BG);draw=ImageDraw.Draw(panel)
        for x,view in enumerate(views):
            panel.paste(cache[('after',view,p)],(x*600,32));draw.text((x*600+12,5),labels[view],font=FONT,fill=(20,20,20))
        frames.append(panel)
        c=Image.new('RGB',(960,550),BG);d=ImageDraw.Draw(c)
        for x,tag in enumerate(('before','after')):
            # Fixed crop for both actors/all phases, no tracking or stabilizing
            # the image in post. The saddle and rider remain in this crop.
            source=cache[(tag,'spear_side',p)].crop((180,210,420,470)).resize((480,520),Image.Resampling.LANCZOS)
            c.paste(source,(x*480,30));d.text((x*480+10,4),tag.capitalize(),font=FONT,fill=(20,20,20))
        close.append(c)
    outputs.append(gif(O/'balanced_three_angles.gif',frames,duration))
    outputs.append(gif(O/'upper_body_before_after.gif',close,duration))
    report={'schema':'r143-native-before-after-layout/1','background_rgb':BG,'new_render_manifest_sha256':sha(O/'full_render_manifest.json'),
        'baseline_manifest_sha256':sha(P/'entry_gallop_stop_full_render_manifest.json'),'outputs':outputs,
        'no_material_lighting_texture_edits':True,'full_motion_original_timing':True,'source_rgba_unchanged_before_layout':True,'installed':False}
    (O/'layout_manifest.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    print('R143 complete comparison: 73 phases, three identical cameras, exact old renders, fixed close crop',flush=True)

if __name__=='__main__':main()
