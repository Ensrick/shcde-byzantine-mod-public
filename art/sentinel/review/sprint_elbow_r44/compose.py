"""Decode every sprint phase, with original cadence quantized for GIF."""
import importlib.util,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;MEDIA=Path('D:/CodexArtReviews/sentinel_sprint_elbow_r44');OUT=MEDIA/'out'
sp=importlib.util.spec_from_file_location('r42_sheets',HERE.parent/'idle_r32/compose.py');s=importlib.util.module_from_spec(sp);sp.loader.exec_module(s)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    receipt=json.loads((HERE/'preservation.json').read_text());duration=receipt['duration_s']['run'];records={}
    ticks=[round(j/32*duration*100) for j in range(33)];durations=[10*(b-a) for a,b in zip(ticks,ticks[1:])]
    for view in ('front','left','right','rear','quarter','game'):
        files=sorted(OUT.glob('run_'+view+'_*.png'));assert len(files)==32
        frames=[s.picture(p) for p in files];dest=MEDIA/f'sentinel_sprint_{view}_r44.gif'
        frames[0].save(dest,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2)
        gif=Image.open(dest);decoded=[];times=[];total=0
        for j in range(gif.n_frames):gif.seek(j);times.append(total/1000);decoded.append(gif.convert('RGB'));total+=gif.info['duration']
        assert gif.n_frames==32 and abs(total-duration*1000)<5
        sheet=OUT/f'decoded_run_{view}_complete.jpg';s.sheet(decoded,[f'{view} {t:.2f}s' for t in times],sheet,w=180,h=210,cols=8)
        records[view]={'path':dest.as_posix(),'sha256':sha(dest),'decoded_frames':gif.n_frames,'duration_ms':total,'sheet':sheet.as_posix(),'sheet_sha256':sha(sheet)}
    pairs=[]
    for j in range(32):
        pair=Image.new('RGB',(720,444),s.BG);draw=ImageDraw.Draw(pair)
        for col,view in enumerate(('quarter','right')):pair.paste(s.picture(OUT/f'run_{view}_{j+1:04}.png'),(col*360,24));draw.text((col*360+8,5),'Sprint - '+view,font=s.FONT,fill='white')
        pairs.append(pair)
    dest=MEDIA/'sentinel_sprint_r44.gif';pairs[0].save(dest,save_all=True,append_images=pairs[1:],duration=durations,loop=0,disposal=2)
    comparison=Image.new('RGB',(720,444),s.BG);draw=ImageDraw.Draw(comparison)
    for col,version in enumerate(('R43','R44')):
        comparison.paste(s.picture(OUT/f'proof_{version}_0001.png'),(col*360,24));draw.text((col*360+8,5),'Before' if col==0 else 'Bent elbow / upright',font=s.FONT,fill='white')
    comparison.save(OUT/'posture_before_after.jpg',quality=94)
    records['display']={'path':dest.as_posix(),'sha256':sha(dest),'duration_ms':ticks[-1]*10}
    (HERE/'media_audit.json').write_text(json.dumps({'candidate_sha256':receipt['candidate_sha256'],'actions':{'run':records},'coverage':'32 original-phase samples per six production views. Native sprint2/3s; GIF centisecond quantization670ms. Future scheduler/root speed remains separate.'},indent=2)+'\n')
if __name__=='__main__':main()
