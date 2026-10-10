"""Neutral-background review layout from exact native RGBA renders, no asset edits."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
O=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
BG=(139,139,139)
def image(path,size=None):
    src=Image.open(path).convert('RGBA');dst=Image.new('RGBA',src.size,BG+(255,));dst.alpha_composite(src)
    dst=dst.convert('RGB')
    return dst.resize(size,Image.Resampling.LANCZOS) if size else dst
def main():
    kind=sys.argv[1];mode=sys.argv[2] if len(sys.argv)>2 else 'full'
    rec=json.loads((O/(kind+'_'+mode+'_render_manifest.json')).read_text(encoding='utf-8'))
    rows=rec['frames'];by={(r['view'],r['phase']):r for r in rows}
    phases=sorted(set(r['phase'] for r in rows));views=list(rec['views'])
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
    label={'quarter':'Front quarter','spear_side':'Spear side','game':'Game view'}
    selected=([0,24,36,54,84,102,114,144] if kind=='entry_gallop_stop' else [0,80,160,240,320])
    selected=[min(phases,key=lambda p:abs(p-x)) for x in selected]
    sheet=Image.new('RGB',(360*len(selected),424*len(views)),BG)
    for y,view in enumerate(views):
        for x,p in enumerate(selected):
            r=by[view,p];sheet.paste(image(O/r['file'],(360,408)),(x*360,y*424+16))
            ImageDraw.Draw(sheet).text((x*360+8,y*424+2),f'{label[view]}  {p/30:.2f}s',font=font,fill=(25,25,25))
    dest=O/(kind+'_'+mode+'_phases.jpg');sheet.save(dest,quality=92)
    outputs=[{'file':dest.name,'sha256':sha(dest)}]
    if mode=='full':
        frames=[]
        for p in phases:
            panel=Image.new('RGB',(600*len(views),712),BG);d=ImageDraw.Draw(panel)
            for x,view in enumerate(views):
                r=by[view,p];panel.paste(image(O/r['file']),(x*600,32));d.text((x*600+12,5),label[view],font=font,fill=(25,25,25))
            frames.append(panel)
        dest=O/(kind+'_three_angles.gif')
        swatches=Image.new('RGB',(256*8,128*((len(frames)+7)//8)),BG)
        for i,im in enumerate(frames):swatches.paste(im.resize((256,128),Image.Resampling.LANCZOS),((i%8)*256,(i//8)*128))
        palette=swatches.quantize(colors=256,method=Image.Quantize.MEDIANCUT)
        frames=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames]
        # GIF uses whole-centisecond durations: 60/70/70ms per three 15fps frames.
        durations=[(60,70,70)[i%3] for i in range(len(frames))];durations[-1]=500
        frames[0].save(dest,save_all=True,append_images=frames[1:],duration=durations,loop=0,optimize=False,disposal=2)
        outputs.append({'file':dest.name,'sha256':sha(dest),'frames':len(frames),'seconds':sum(durations)/1000})
        hero=[im.crop((0,0,600,712)) for im in frames]
        hero_path=O/(kind+'_quarter.gif')
        hero[0].save(hero_path,save_all=True,append_images=hero[1:],duration=durations,loop=0,optimize=False,disposal=2)
        with Image.open(hero_path) as saved:
            total=0
            for i in range(saved.n_frames):saved.seek(i);total+=saved.info['duration']
            assert total==sum(durations),'Hero lost source playback duration'
            hero_frames=saved.n_frames
        outputs.append({'file':hero_path.name,'sha256':sha(hero_path),'source_frames':len(frames),'decoded_frames':hero_frames})
        with Image.open(dest) as gif:
            clocks=[];total=0
            for i in range(gif.n_frames):gif.seek(i);clocks.append(total);total+=gif.info['duration']
            assert total==sum(durations),'Multi-angle GIF lost source playback duration'
            decoded=Image.new('RGB',(360*len(selected),424),BG)
            for x,p in enumerate(selected):
                idx=phases.index(p);time=sum(durations[:idx]);j=max(i for i,t in enumerate(clocks) if t<=time)
                gif.seek(j);im=gif.convert('RGB').crop((0,32,600,712));decoded.paste(im.resize((360,408),Image.Resampling.LANCZOS),(x*360,16))
            decoded.save(O/(kind+'_gif_decoded.jpg'),quality=92)
        outputs.append({'file':kind+'_gif_decoded.jpg','sha256':sha(O/(kind+'_gif_decoded.jpg'))})
    report={'schema':'r142-neutral-review-layout/1','kind':kind,'mode':mode,'background_rgb':BG,'source_manifest_sha256':sha(O/(kind+'_'+mode+'_render_manifest.json')),
        'source_rgba_pixels_preserved_before_layout':True,'no_lighting_or_material_edits':True,'outputs':outputs,'installed':False}
    (O/(kind+'_'+mode+'_layout_manifest.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('R142 review layout',kind,mode,len(phases),'phases',flush=True)
if __name__=='__main__':main()
