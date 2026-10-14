"""Native-pixel overview of eight relative moving shots; forward pixels reused exactly."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
O=Path(__file__).resolve().parent;R=O.parents[3];bank=json.loads((O/'inputs.json').read_bytes())['bank'];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',14)
native=[]
for row in bank:
    index=row['index'];p=R/row['native_render'] if index==0 else O/('native_render_'+str(index)+'.json');m=json.loads(p.read_bytes());assert m['source_sha256']==(row['candidate_sha256'] if index==0 else json.loads((R/m['source_record']).read_bytes())['candidate_sha256']);frames=[a for a in m['frames'] if a['view'] in ('full_quarter','close_quarter','close_rear')];assert len(frames)==240
    for a in frames:assert sha(R/a['file'])==a['sha256']
    native.append({**row,**{k:m[k] for k in ('source_record','audit','raw_receipt') if k in m},'candidate':m['source'],'candidate_sha256':m['source_sha256'],'frames':frames})
(O/'native_bank.json').write_text(json.dumps({'bank':native,'duration_ms':4000,'review_fps':20,'installed':False},indent=2)+'\n')
for view,size in (('full_quarter',(320,426)),('close_quarter',(400,540)),('close_rear',(400,540))):
    w,h=size;frames=[]
    for i in range(80):
        out=Image.new('RGB',(w*4,(h+48)*2),(165,165,165));draw=ImageDraw.Draw(out)
        for row in native:
            n=row['index'];x=n%4*w;y=n//4*(h+48);a=next(a for a in row['frames'] if (a['index'],a['view'])==(i,view));im=Image.open(R/a['file']).convert('RGBA')
            if im.size!=size:im=im.resize(size,Image.Resampling.LANCZOS)
            out.paste(im,(x,y+48),im);draw.text((x+10,y+4),str(n+1)+'. '+row['label'],fill=(12,12,12),font=font);draw.text((x+10,y+27),'Approved forward carry' if n==0 else 'New moving carry for review',fill=(35,35,35),font=small)
        frames.append(out)
    dest=O/('eight_'+view+'.gif');assert not dest.exists();frames[0].save(dest,save_all=True,append_images=frames[1:],duration=50,loop=0,disposal=2,optimize=False);gif=Image.open(dest);assert gif.n_frames==80;frames[40].save(O/('eight_'+view+'_peak.jpg'),quality=96)
    for row in native:
        n=row['index'];phases=list(range(0,80,2)) if view=='full_quarter' else list(range(80))
        for part in range((len(phases)+39)//40):
            proof=Image.new('RGB',(1600,1080),(165,165,165));d=ImageDraw.Draw(proof)
            for j,k in enumerate(phases[part*40:(part+1)*40]):
                gif.seek(k);im=gif.convert('RGB').crop((n%4*w,n//4*(h+48)+48,(n%4+1)*w,n//4*(h+48)+h+48));im=ImageOps.contain(im,(160,235));x=j%10*160;y=j//10*270;proof.paste(im,(x+(160-im.width)//2,y+25));d.text((x+4,y+5),str(k)+' | '+format(k/20,'.2f')+'s',fill=(8,8,8))
            proof.save(O/('aim_'+str(n)+'_'+view+'_decoded_'+str(part)+'.jpg'),quality=96)
    print('Composed',dest.name,'80 frames / 4 seconds / eight relative aims.')
