"""Copy verified native renders and package complete, original-timing loops."""
from pathlib import Path
import hashlib,json,shutil
from PIL import Image,ImageDraw
from evidence import write_evidence

root=Path('C:/CodexArtBackups/lord-varangian/skirt_restore_r29')
review=root/'review_attachment_v1'
out=Path('C:/Users/danjo/Downloads/Lord_Skirt_R29')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
media=json.loads((review/'render.json').read_text())
assert sha(media['source'])==media['source_sha256']
out.mkdir(exist_ok=False)
records={}
for n,h in media['views'].items():
    p=review/(n+'.png');assert sha(p)==h
    shutil.copyfile(p,out/p.name);records[p.name]=sha(out/p.name)
for name in ['quarter','left_side','rear']:
    files=sorted((review/(name+'_walk')).glob('*.png'));assert len(files)==60
    frames=[Image.open(p).convert('RGB') for p in files]
    assert all(f.size==(360,432) for f in frames)
    gif=out/(name+'_walk.gif')
    frames[0].save(gif,save_all=True,append_images=frames[1:],duration=[30,30,40]*20,loop=0,optimize=False,disposal=2)
    with Image.open(gif) as g:
        assert g.n_frames==60;times=[]
        for i in range(g.n_frames):g.seek(i);times.append(g.info['duration'])
        assert sum(times)==2000
    records[gif.name]=sha(gif)
    for page in range(3):
        sheet=Image.new('RGB',(1800,1808),(42,42,42));draw=ImageDraw.Draw(sheet)
        for j in range(20):
            i=page*20+j;x=j%5*360;y=j//5*452
            sheet.paste(frames[i],(x,y));draw.text((x+5,y+434),f'Native frame {240+i*2}',fill='white')
        p=out/f'{name}_frames_{page+1}.jpg';sheet.save(p,quality=94);records[p.name]=sha(p)
    phase=Image.new('RGB',(2160,452),(42,42,42));draw=ImageDraw.Draw(phase)
    for j,i in enumerate([0,10,20,30,40,50]):
        phase.paste(frames[i],(j*360,0));draw.text((j*360+5,434),f'Frame {240+i*2}',fill='white')
    p=out/(name+'_phases.jpg');phase.save(p,quality=94);records[p.name]=sha(p)
write_evidence(out/'MEDIA.json',dict(candidate=media['source'],sha256=media['source_sha256'],native_fps=60,playback_frames=60,duration_ms=2000,files=records,scope='Three complete native-render loops; GIF palette quantization and labeled contact sheets only. No paint/cosmetic corrections. Cape hidden during skirt fitting.'))
print(out)
