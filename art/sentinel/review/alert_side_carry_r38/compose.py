"""Encode eight-second loops and decode every displayed frame for pixel review."""
import importlib.util,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;MEDIA=Path('D:/CodexArtReviews/sentinel_alert_side_carry_r38');OUT=MEDIA/'out'
sp=importlib.util.spec_from_file_location('r33_sheet_tools',HERE.parent/'idle_r32/compose.py');old=importlib.util.module_from_spec(sp);sp.loader.exec_module(old)
def main():
    receipt=json.loads((HERE/'preservation.json').read_text());records={}
    for view in ('front','left','right','rear','close','game'):
        files=sorted(OUT.glob(view+'_*.png'));assert len(files)==121,(view,len(files))
        frames=[old.picture(p) for p in files];indices=[int(p.stem.rsplit('_',1)[1])-1 for p in files]
        ticks=[round(j/30*100) for j in indices];durations=[10*(b-aa) for aa,b in zip(ticks,ticks[1:]+[807])]
        dest=MEDIA/f'sentinel_alert_{view}_r38.gif';frames[0].save(dest,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2)
        gif=Image.open(dest);decoded=[];times=[];total=0
        for i in range(gif.n_frames):
            gif.seek(i);times.append(total/1000);decoded.append(gif.convert('RGB'));total+=gif.info['duration']
        assert total==8070
        old.sheet(decoded,[f'{view} {t:.2f}s' for t in times],OUT/f'decoded_{view}_complete.jpg')
        records[view]={'path':dest.name,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'source_samples':len(files),'decoded_frames':len(decoded),'duration_ms':total,'decoded_times_s':times,'size':gif.size}
    proof=Image.new('RGB',(6*180,6*234),old.BG);draw=ImageDraw.Draw(proof)
    for row,view in enumerate(('front','left','right','rear','close','game')):
        files=sorted(OUT.glob(view+'_*.png'))
        for col,j in enumerate((0,24,48,72,96,120)):
            im=old.picture(files[j]);im.thumbnail((180,210));xx,yy=col*180,row*234;proof.paste(im,(xx+(180-im.width)//2,yy));draw.text((xx+3,yy+212),f'{view} {j/15:.2f}s',font=old.FONT,fill='white')
    proof.save(OUT/'fixed_views_cycle.jpg')
    compare=Image.new('RGB',(720,888),old.BG);draw=ImageDraw.Draw(compare)
    for row,view in enumerate(('front','side')):
        for col,label in enumerate(('before','after')):
            im=old.picture(OUT/f'{label}_hand_{view}.png');compare.paste(im,(col*360,row*444+24))
            draw.text((col*360+8,row*444+5),f'{label.upper()} - {view}',font=old.FONT,fill='white')
    compare.save(OUT/'hand_before_after.jpg',quality=95)
    whole=Image.new('RGB',(720,888),old.BG);draw=ImageDraw.Draw(whole)
    for row,view in enumerate(('whole','quarter')):
        for col,label in enumerate(('before','after')):
            im=old.picture(OUT/f'{label}_{view}_0001.png');whole.paste(im,(col*360,row*444+24));draw.text((col*360+8,row*444+5),f'{label.upper()} - {view}',font=old.FONT,fill='white')
    whole.save(OUT/'stance_before_after.jpg',quality=95)
    left=Image.new('RGB',(720,888),old.BG);draw=ImageDraw.Draw(left)
    for row,view in enumerate(('front','side')):
        for col,label in enumerate(('before','after')):
            im=old.picture(OUT/f'{label}_left_arm_{view}.png');left.paste(im,(col*360,row*444+24));draw.text((col*360+8,row*444+5),f'{label.upper()} - left {view}',font=old.FONT,fill='white')
    left.save(OUT/'left_carry_before_after.jpg',quality=95)
    (HERE/'media_audit.json').write_text(json.dumps({'candidate_sha256':receipt['candidate_sha256'],'views':records,'coverage':'Complete eight-second loop sampled at 15fps, inclusive endpoint plus 70ms end hold; every decoded GIF frame sheet. Static review, no live playback.'},indent=2)+'\n')
if __name__=='__main__':main()
