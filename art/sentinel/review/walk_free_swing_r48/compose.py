"""Uniform preview cadence and complete decoded equipped motion sheets."""
import importlib.util,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;MEDIA=Path('D:/CodexArtReviews/sentinel_walk_free_swing_r48');OUT=MEDIA/'out'
sp=importlib.util.spec_from_file_location('r48_sheets',HERE.parent/'idle_r32/compose.py');s=importlib.util.module_from_spec(sp);sp.loader.exec_module(s)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    receipt=json.loads((HERE/'preservation.json').read_text());records={}
    for view in ('front','left','right','rear','quarter','game'):
        files=sorted(OUT.glob('walk_'+view+'_*.png'));assert len(files)==40
        frames=[s.picture(p) for p in files];dest=MEDIA/f'sentinel_walk_{view}_r48.gif';frames[0].save(dest,save_all=True,append_images=frames[1:],duration=30,loop=0,disposal=2)
        gif=Image.open(dest);decoded=[];times=[];total=0
        for j in range(gif.n_frames):gif.seek(j);times.append(total/1000);decoded.append(gif.convert('RGB'));total+=gif.info['duration']
        assert gif.n_frames==40 and total==1200
        sheet=OUT/f'decoded_walk_{view}_complete.jpg';s.sheet(decoded,[f'{view} {t:.2f}s' for t in times],sheet,w=180,h=210,cols=8)
        records[view]={'path':dest.as_posix(),'sha256':sha(dest),'decoded_frames':gif.n_frames,'duration_ms':total,'sheet':sheet.as_posix(),'sheet_sha256':sha(sheet)}
    pairs=[]
    for j in range(40):
        pair=Image.new('RGB',(720,444),s.BG);draw=ImageDraw.Draw(pair)
        for col,view in enumerate(('front','right')):pair.paste(s.picture(OUT/f'walk_{view}_{j+1:04}.png'),(col*360,24));draw.text((col*360+8,5),'Walk - '+view,font=s.FONT,fill='white')
        pairs.append(pair)
    dest=MEDIA/'sentinel_walk_r48.gif';pairs[0].save(dest,save_all=True,append_images=pairs[1:],duration=30,loop=0,disposal=2)
    comp=Image.new('RGB',(720,444),s.BG);draw=ImageDraw.Draw(comp)
    for col,version in enumerate(('R47','R48')):comp.paste(s.picture(OUT/f'proof_{version}_right_0001.png'),(col*360,24));draw.text((col*360+8,5),'Before' if col==0 else 'Clearer free-arm swing',font=s.FONT,fill='white')
    comp.save(OUT/'swing_before_after.jpg',quality=94);
    s.sheet([s.picture(OUT/f'proof_{version}_right_{j+1:04}.png') for version in ('R47','R48') for j in (0,8,16,24)],[version+' '+str(j/32*1.2)+'s' for version in ('R47','R48') for j in (0,8,16,24)],OUT/'swing_extremes_before_after.jpg',w=360,h=440,cols=4);
    files=sorted(OUT.glob('diagnostic_no_shield_right_*.png'));assert len(files)==4;s.sheet([s.picture(p) for p in files],['Shield hidden - diagnostic '+str(j) for j in range(4)],OUT/'unobstructed_right.jpg',w=360,h=440,cols=4); records['display']={'path':dest.as_posix(),'sha256':sha(dest),'duration_ms':1200}
    (HERE/'media_audit.json').write_text(json.dumps({'candidate_sha256':receipt['candidate_sha256'],'actions':{'walk':records},'coverage':'All40 decoded phases in six fixed production views, uniform30ms preview cadence.Exact1.2second GIF/native loop; root/game speed remains separate.'},indent=2)+'\n')
if __name__=='__main__':main()
