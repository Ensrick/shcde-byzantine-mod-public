"""Native render layout and every decoded GIF frame; no painted edits."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
O=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((O/'render_manifest_clean.json').read_bytes());files=[]
for ident in sorted({r['action'] for r in manifest['frames']}):
    frames=[]
    for f in range(691,811,2):
        canvas=Image.new('RGB',(900,480),(155,155,155));draw=ImageDraw.Draw(canvas)
        for j,view in enumerate(('right','rear','front_quarter')):
            row=next(r for r in manifest['frames'] if r['action']==ident and r['view']==view and r['frame']==f);p=O/row['file'];assert sha(p)==row['sha256'];im=Image.open(p).convert('RGBA').resize((300,450),Image.Resampling.LANCZOS);canvas.paste(im,(300*j,30),im);draw.text((300*j+8,9),view.replace('_',' ').title()+' '+str(round((f-691)/30,2))+'s',fill=(15,15,15))
        frames.append(canvas)
    dest=O/(ident+'_body_sling_clean.gif');frames[0].save(dest,save_all=True,append_images=frames[1:],duration=[60,70,70]*20,loop=0,optimize=False,disposal=2);files.append({'file':dest.name,'sha256':sha(dest)})
    decoded=Image.open(dest);assert decoded.n_frames==60;duration=0;images=[]
    for i in range(60):decoded.seek(i);duration+=decoded.info['duration'];images.append(decoded.convert('RGB'))
    assert duration==4000
    for j,view in enumerate(('right','rear','front_quarter')):
        sheet=Image.new('RGB',(1500,1500),(155,155,155));draw=ImageDraw.Draw(sheet)
        for i,im in enumerate(images):
            tile=im.crop((300*j,30,300*(j+1),480)).resize((150,225),Image.Resampling.LANCZOS);x=(i%10)*150;y=(i//10)*250;sheet.paste(tile,(x,y+20));draw.text((x+4,y+4),str(i)+' '+str(round(i/15,2))+'s',fill=(20,20,20))
        dest=O/(ident+'_'+view+'_all_frames_clean.jpg');sheet.save(dest,quality=94);files.append({'file':dest.name,'sha256':sha(dest)})
    proof=Image.new('RGB',(1800,480),(155,155,155));proof.paste(frames[0],(0,0));proof.paste(frames[30],(900,0));dest=O/(ident+'_rest_turn_clean.jpg');proof.save(dest,quality=95);files.append({'file':dest.name,'sha256':sha(dest)})
(O/'layout_manifest_clean.json').write_text(json.dumps({'schema':'r152-native-layout/2','operations':'Labels, plain backing, resizing and decoded contact sheets only','frames_per_gif':60,'duration_ms':4000,'files':files},indent=2)+'\n',encoding='utf-8');print('Complete three-camera clips and decoded sheets assembled')
