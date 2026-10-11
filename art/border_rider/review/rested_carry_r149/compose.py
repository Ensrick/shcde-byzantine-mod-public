"""Decode complete GIFs for review; labels/backing only, no model retouch."""
import json,hashlib,os
from pathlib import Path
from PIL import Image,ImageDraw
BASE=Path(__file__).resolve().parent;O=BASE/('trial_'+os.environ['R149_BUILD_LABEL']) if os.environ.get('R149_BUILD_LABEL') else BASE;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((O/'render_manifest.json').read_bytes());files=[]
for ident in sorted({r['action'] for r in manifest['frames']}):
    frames=[]
    for f in range(691,811,2):
        canvas=Image.new('RGB',(800,630),(145,145,145));draw=ImageDraw.Draw(canvas)
        for j,view in enumerate(('left','rear')):
            row=next(r for r in manifest['frames'] if r['action']==ident and r['view']==view and r['frame']==f);p=O/row['file'];assert sha(p)==row['sha256'];im=Image.open(p).convert('RGBA');canvas.paste(im,(400*j,30),im);draw.text((400*j+12,9),('Side' if view=='left' else 'Rear quarter')+' - '+str(round((f-691)/30,2))+'s',fill=(20,20,20))
        frames.append(canvas)
    p=O/(ident+'_close_carry.gif');frames[0].save(p,save_all=True,append_images=frames[1:],duration=[60,70,70]*20,loop=0,optimize=False,disposal=2);files.append({'file':p.name,'sha256':sha(p)})
    decoded=Image.open(p);assert decoded.n_frames==60;duration=0;images=[]
    for i in range(60):decoded.seek(i);duration+=decoded.info['duration'];images.append(decoded.convert('RGB'))
    assert duration==4000
    for j,view in enumerate(('left','rear')):
        sheet=Image.new('RGB',(1800,1680),(145,145,145));draw=ImageDraw.Draw(sheet)
        for i,im in enumerate(images):
            tile=im.crop((400*j,30,400*(j+1),630)).resize((180,260),Image.Resampling.LANCZOS);x=(i%10)*180;y=(i//10)*280;sheet.paste(tile,(x,y+20));draw.text((x+4,y+4),str(i)+' / '+str(round(i/15,2))+'s',fill=(20,20,20))
        q=O/(ident+'_'+view+'_all_frames.jpg');sheet.save(q,quality=94);files.append({'file':q.name,'sha256':sha(q)})
    proof=Image.new('RGB',(1600,630),(145,145,145));proof.paste(frames[0],(0,0));proof.paste(frames[30],(800,0));q=O/(ident+'_rest_turn.jpg');proof.save(q,quality=95);files.append({'file':q.name,'sha256':sha(q)})
(O/'layout_manifest.json').write_text(json.dumps({'schema':'r149-native-review-layout/1','operations':'Labels, plain backing, layout/decoded contact sheets only','frames_per_gif':60,'duration_ms':4000,'files':files},indent=2)+'\n',encoding='utf-8',newline='\n');print('Native loops and full decoded review sheets assembled:',len({r['action'] for r in manifest['frames']}))
