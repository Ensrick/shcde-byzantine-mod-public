"""Encode real dense native samples with GIF-centisecond timing audit."""
import json,hashlib,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE/'out';BG=(48,51,58)
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',13)
def picture(path):
    im=Image.open(path).convert('RGBA');bg=Image.new('RGBA',im.size,BG+(255,));bg.alpha_composite(im);return bg.convert('RGB')
def main():
    receipt=json.loads((HERE/'preservation.json').read_text());records={}
    for view in ('close','front','left','right','rear','game'):
        files=sorted(OUT.glob(view+'_*.png'));assert len(files)>=90,(view,len(files))
        frames=[picture(p) for p in files];indices=[int(p.stem.rsplit('_',1)[1])-1 for p in files]
        # GIF quantizes to 10ms: distribute rounding; do not hold every pose50ms.
        ticks=[round(i/receipt['fps']*100) for i in indices];end=round(receipt['duration_s']*100)+2
        durations=[10*(b-a) for a,b in zip(ticks,ticks[1:]+[end])];assert min(durations)>0
        dest=HERE/f'sentinel_bow_{view}_r30.gif';frames[0].save(dest,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2)
        gif=Image.open(dest);decoded=[];total=0
        for i in range(gif.n_frames):gif.seek(i);decoded.append(gif.convert('RGB'));total+=gif.info['duration']
        assert abs(total/1000-receipt['duration_s'])<.04
        sheet=Image.new('RGB',(1280,172*((len(decoded)+9)//10)),BG);draw=ImageDraw.Draw(sheet)
        for i,im in enumerate(decoded):
            im.thumbnail((128,149));x,y=(i%10)*128,(i//10)*172;sheet.paste(im,(x+(128-im.width)//2,y));draw.text((x+3,y+150),f'{view} {indices[min(i,len(indices)-1)]/60:.2f}s',font=FONT,fill='white')
        sheet.save(OUT/f'decoded_{view}_complete.jpg')
        records[view]={'path':dest.name,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'decoded_frames':gif.n_frames,'duration_ms':total,'durations_ms':durations,'native_sample_indices':indices,'size':gif.size,'bytes':dest.stat().st_size}
    proof=Image.new('RGB',(1620,5*270),BG);draw=ImageDraw.Draw(proof)
    times=receipt['phase_times_s'];anchor=receipt['aim_start_s']
    phases=[('Ready',times[0]),('Nock',times[6]),('Draw',times[15]),('Level',anchor),('Aim down',anchor+.6),('Loose',times[20]),('Follow',times[23]),('Recover',times[28]),('Ready',times[31])]
    for row,view in enumerate(('front','left','right','rear','close')):
        files=sorted(OUT.glob(view+'_*.png'));index={int(p.stem.rsplit('_',1)[1])-1:p for p in files}
        for col,(phase,time_s) in enumerate(phases):
            target=time_s*60;chosen=min(index,key=lambda x:abs(x-target));im=picture(index[chosen]);im.thumbnail((180,245));x,y=col*180,row*270
            proof.paste(im,(x+(180-im.width)//2,y));draw.text((x+3,y+246),f'{view} {phase} {chosen/60:.2f}s',font=FONT,fill='white')
    proof.save(OUT/'fixed_views_phases.jpg')
    comparison=Image.new('RGB',(1080,450),BG);draw=ImageDraw.Draw(comparison)
    for i,(name,label) in enumerate([('comparison_before_0001.png','Approved level aim'),('comparison_after_0001.png','Downward aim'),('diagnostic_no_shield_0001.png','Downward aim, back shield hidden')]):
        comparison.paste(picture(OUT/name),(i*360,0));draw.text((i*360+5,423),label,font=FONT,fill='white')
    comparison.save(OUT/'before_after_aim.jpg')
    (HERE/'media_audit.json').write_text(json.dumps({'candidate_sha256':receipt['candidate_sha256'],'views':records,'coverage':'Complete native 30fps sampled action, explicit irregular final sample; decoded GIF centisecond cadence checked. Not an in-game playback test.'},indent=2)+'\n')
if __name__=='__main__':main()
