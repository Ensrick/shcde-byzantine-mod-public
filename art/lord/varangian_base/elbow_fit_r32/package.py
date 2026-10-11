"""Verify and package three complete native-render views at original timing."""
from pathlib import Path
import hashlib,json,shutil,sys
from PIL import Image,ImageDraw
root=Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32')
out=Path(sys.argv[1]);prefix=sys.argv[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
records={};source=None;source_hash=None
out.mkdir(exist_ok=False)
for view in ['quarter','right_quarter','left_side']:
    folder=root/(prefix+'__'+view);r=json.loads((folder/'render.json').read_text())
    assert r['view']==view and sha(r['source'])==r['source_sha256']
    if source is None:source=r['source'];source_hash=r['source_sha256']
    assert source==r['source'] and source_hash==r['source_sha256']
    p=folder/(view+'.png');assert sha(p)==r['still_sha256'];shutil.copyfile(p,out/p.name);records[p.name]=sha(out/p.name)
    files=sorted((folder/(view+'_walk')).glob('*.png'));assert len(files)==60
    frames=[]
    for p in files:
        assert sha(p)==r['frames'][p.name];f=Image.open(p).convert('RGB');assert f.size==(360,432);frames.append(f)
    gif=out/(view+'_walk.gif');frames[0].save(gif,save_all=True,append_images=frames[1:],duration=[30,30,40]*20,loop=0,optimize=False,disposal=2)
    with Image.open(gif) as g:
        assert g.n_frames==60;times=[]
        for i in range(60):g.seek(i);times.append(g.info['duration'])
        assert sum(times)==2000
    records[gif.name]=sha(gif)
    for page in range(3):
        sheet=Image.new('RGB',(1800,1808),(42,42,42));draw=ImageDraw.Draw(sheet)
        for j in range(20):
            index=page*20+j;x=j%5*360;y=j//5*452;sheet.paste(frames[index],(x,y));draw.text((x+5,y+434),f'Native frame {240+index*2}',fill='white')
        p=out/f'{view}_frames_{page+1}.jpg';sheet.save(p,quality=94);records[p.name]=sha(p)
    sheet=Image.new('RGB',(2160,452),(42,42,42));draw=ImageDraw.Draw(sheet)
    for j,index in enumerate([0,10,20,30,40,50]):sheet.paste(frames[index],(j*360,0));draw.text((j*360+5,434),f'Frame {240+index*2}',fill='white')
    p=out/(view+'_phases.jpg');sheet.save(p,quality=94);records[p.name]=sha(p)
(out/'MEDIA.json').write_text(json.dumps(dict(candidate=source,sha256=source_hash,native_fps=60,playback_frames=60,duration_ms=2000,files=records,scope='Three complete source-verified native-render loops. GIF palette conversion and labelled contact sheets only; no cosmetic editing. Elbow fitting review, cape hidden; no sprite export/install.'),indent=2))
print(out)
