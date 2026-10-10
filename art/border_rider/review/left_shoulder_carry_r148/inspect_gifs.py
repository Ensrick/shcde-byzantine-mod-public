import hashlib,json
from pathlib import Path
from PIL import Image,ImageDraw
O=Path(__file__).resolve().parent;out=[]
for ident in ('standing_aim_0','moving_aim_4'):
    gif=Image.open(O/(ident+'_left_shoulder.gif'));assert gif.n_frames==60;duration=0;decoded=[]
    for i in range(60):
        gif.seek(i);duration+=gif.info['duration'];decoded.append(gif.convert('RGB'))
    assert duration==4000
    for j,view in enumerate(('left','rear','game')):
        sheet=Image.new('RGB',(1800,1620),(139,139,139));d=ImageDraw.Draw(sheet)
        for i,frame in enumerate(decoded):
            tile=frame.crop((420*j,30,420*(j+1),600)).resize((180,244),Image.Resampling.LANCZOS);x=(i%10)*180;y=(i//10)*270;sheet.paste(tile,(x,y+22));d.text((x+5,y+6),str(i)+' / '+str(round(i/15,2))+'s',fill=(20,20,20))
        p=O/(ident+'_'+view+'_all_frames.jpg');sheet.save(p,quality=93);out.append({'file':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'frames':60,'view':view,'duration_ms':duration})
(O/'all_frames_manifest.json').write_text(json.dumps({'schema':'r148-decoded-full-gif-sheets/1','files':out},indent=2)+'\n',encoding='utf-8',newline='\n')
print('Six complete decoded GIF sheets; all60 phases at4000ms verified.')
