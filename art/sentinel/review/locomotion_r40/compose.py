"""Encode full loops and expose every decoded frame for visual review."""
import importlib.util,json,hashlib,math
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;MEDIA=Path('D:/CodexArtReviews/sentinel_locomotion_r40');OUT=MEDIA/'out'
sp=importlib.util.spec_from_file_location('r40_sheets',HERE.parent/'idle_r32/compose.py');s=importlib.util.module_from_spec(sp);sp.loader.exec_module(s)
def main():
    receipt=json.loads((HERE/'preservation.json').read_text());records={}
    for kind,duration in receipt['duration_s'].items():
        records[kind]={}
        for view in ('front','left','right','rear','quarter','game'):
            files=sorted(OUT.glob(kind+'_'+view+'_*.png'));assert len(files)==32,(kind,view,len(files))
            frames=[s.picture(p) for p in files];ticks=[round(j/32*duration*100) for j in range(33)];durations=[10*(b-a) for a,b in zip(ticks,ticks[1:])]
            dest=MEDIA/f'sentinel_{kind}_{view}_r40.gif';frames[0].save(dest,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2)
            gif=Image.open(dest);decoded=[];times=[];total=0
            for i in range(gif.n_frames):
                gif.seek(i);times.append(total/1000);decoded.append(gif.convert('RGB'));total+=gif.info['duration']
            assert total==round(duration*1000)
            s.sheet(decoded,[f'{view} {t:.2f}s' for t in times],OUT/f'decoded_{kind}_{view}_complete.jpg',w=180,h=210,cols=8)
            records[kind][view]={'path':str(dest),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'source_samples':32,'decoded_frames':len(decoded),'duration_ms':total,'times_s':times,'size':gif.size,'decoded_sheet':str(OUT/f'decoded_{kind}_{view}_complete.jpg')}
        sheet=Image.new('RGB',(180*8,234*6),s.BG);draw=ImageDraw.Draw(sheet)
        for row,view in enumerate(('front','left','right','rear','quarter','game')):
            for col,j in enumerate(range(0,32,4)):
                im=s.picture(OUT/f'{kind}_{view}_{j+1:04}.png');im.thumbnail((180,210));xx=col*180;yy=row*234;sheet.paste(im,(xx+(180-im.width)//2,yy));draw.text((xx+2,yy+211),f'{view} {j/32*duration:.2f}s',font=s.FONT,fill='white')
        sheet.save(OUT/f'{kind}_fixed_views.jpg',quality=95)
        pairs=[]
        for j in range(32):
            pair=Image.new('RGB',(720,444),s.BG);draw=ImageDraw.Draw(pair)
            for col,view in enumerate(('quarter','right')):
                pair.paste(s.picture(OUT/f'{kind}_{view}_{j+1:04}.png'),(col*360,24));draw.text((col*360+8,5),kind.title()+' - '+view,font=s.FONT,fill='white')
            pairs.append(pair)
        dest=MEDIA/f'sentinel_{kind}_r40.gif';pairs[0].save(dest,save_all=True,append_images=pairs[1:],duration=durations,loop=0,disposal=2)
        records[kind]['display']={'path':str(dest),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'views':['quarter','right'],'duration_ms':round(duration*1000)}
    (HERE/'media_audit.json').write_text(json.dumps({'candidate_sha256':receipt['candidate_sha256'],'actions':records,'coverage':'32 unique carrier-compatible phases per complete loop, six fixed production-material views. Every GIF decoded and sheeted; static decoded review, not live playback. Walk 1.2s at Crossbowman cadence; run .96s art audition, future scheduler pace must be bound separately.'},indent=2)+'\n')
if __name__=='__main__':main()
