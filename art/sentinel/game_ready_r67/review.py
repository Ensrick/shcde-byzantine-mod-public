"""Inspect rendered masks/poses and produce native-timed melee review media."""
import argparse, hashlib, importlib.util, json, wave, shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);ap.add_argument('--baseline-root',type=Path,required=True);ap.add_argument('--downloads',type=Path,required=True)
    args=ap.parse_args();root=args.root;old=args.baseline_root
    import sys
    sys.path.insert(0,str(HERE.parent/'game_ready_r66'))
    path=HERE.parent/'game_ready_r66/audit.py';spec=importlib.util.spec_from_file_location('audit',path);audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
    audit.slots.BLOCKS=('sweep',)
    audit.slots.frames=lambda b:((p,f,False,840+p*8+f) for p in range(6) for f in range(8))
    import sys
    saved=sys.argv;sys.argv=['audit','--root',str(root)];audit.main();sys.argv=saved
    palette=json.loads((HERE.parent/'review/team_palette_r64/native_palette.json').read_text());red=next(c['rgb'] for c in palette['colours'] if c['index']==1)
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
    views=((3,'Front'),(1,'Side'),(2,'Quarter'),(7,'Rear'))
    def sprite(base,group,phase,facing,scale=.85):
        p=base/f'pattern_1/finished/{group}';key=f'{group}_p{phase:02d}_f{facing}'
        c=np.array(Image.open(p/(key+'.png')).convert('RGBA'));m=np.array(Image.open(p/(key+'_m.png')).convert('RGBA'))
        a=m[:,:,:1]/255;c[:,:,:3]=np.rint(c[:,:,:3]*((1-a)+a*np.array(red))).clip(0,255).astype(np.uint8)
        # Common ground-anchored crop; no per-frame recentering.
        im=Image.fromarray(c).crop((112,128,280,270))
        return im.resize((round(im.width*scale*2),round(im.height*scale*2)),Image.Resampling.NEAREST)
    for group,base,order in [('chop',old,[1,2,3,4,5,6,6,6,5,4,3,2]),('sweep',root,[1,2,3,4,5,6])]:
        frames=[]
        for entry,phase in enumerate(order):
            frame=Image.new('RGB',(600,560),(42,45,48));d=ImageDraw.Draw(frame)
            for i,(facing,name) in enumerate(views):
                x=i%2*300;y=i//2*280;d.text((x+8,y+4),name+f' / {group} / entry {entry+1}',font=font,fill='white')
                im=sprite(base,group,phase,facing);frame.paste(im,(x+7,y+32),im)
            frames.append(frame)
        frames[0].save(root/f'melee_{group}_native.gif',save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=False)
        # Every temporal entry, not only the first decoded GIF frame.
        sheet=Image.new('RGB',(600*3,560*((len(frames)+2)//3)),(42,45,48))
        for i,frame in enumerate(frames):sheet.paste(frame,(i%3*600,i//3*560))
        sheet.save(root/f'melee_{group}_decoded.jpg',quality=95)
    scale=Image.new('RGB',(620,320),(42,45,48));d=ImageDraw.Draw(scale)
    for i,factor in enumerate((1,.85)):
        d.text((i*310+10,10),'Previous size' if i==0 else '85% size',font=font,fill='white')
        im=sprite(old,'walk',1,3,factor)
        scale.paste(im,(round(i*310+155-80*2*factor),round(280-112*2*factor)),im)
    scale.save(root/'scale_comparison.png')
    audio=root/'axe_audio_review';audio.mkdir(exist_ok=True);sources=[]
    for i,p in enumerate(sorted(args.downloads.glob('axe_striking_medieva_*.wav')),1):
        target=audio/f'axe_recording_{i}.wav';shutil.copy2(p,target)
        with wave.open(str(p)) as wav:rate=wav.getframerate();duration=wav.getnframes()/rate;channels=wav.getnchannels();width=wav.getsampwidth()
        sources.append({'source_filename':p.name,'review_filename':target.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'duration_s':duration,'channels':channels,'sample_width':width,'rate':rate})
    (root/'axe_audio_sources.json').write_text(json.dumps({'sources':sources,'custom_strikes_installed':False,'native_axe_kills':'240/241/242','listening_review':'pending'},indent=2)+'\n')
    print(json.dumps({'review_gifs':['melee_chop_native.gif','melee_sweep_native.gif'],'axe_recordings':sources}))
if __name__=='__main__':main()
