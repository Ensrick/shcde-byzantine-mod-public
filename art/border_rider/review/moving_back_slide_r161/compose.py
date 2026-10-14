"""Native-pixel layout only; decode the complete exported movies for self-review."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
O=Path(__file__).resolve().parent;R=O.parents[3];m=json.loads((O/'native_render.json').read_bytes());font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for name,views,size in (('moving_forward_full',('full_quarter','full_side'),(480,640)),('moving_forward_close',('close_quarter','close_rear'),(400,540))):
    w,h=size;frames=[]
    for i in range(80):
        out=Image.new('RGB',(w*2,h+48),(165,165,165));draw=ImageDraw.Draw(out)
        for j,view in enumerate(views):
            row=next(a for a in m['frames'] if (a['index'],a['view'])==(i,view));p=R/row['file'];assert sha(p)==row['sha256'];im=Image.open(p).convert('RGBA');assert im.size==size;out.paste(im,(j*w,48),im);draw.text((j*w+10,5),view.replace('_',' ')+' | '+format(i/20,'.2f')+'s',fill=(12,12,12),font=font);draw.text((j*w+10,26),'Moving forward shot / new carry',fill=(35,35,35),font=font)
        frames.append(out)
    dest=O/(name+'.gif');assert not dest.exists();frames[0].save(dest,save_all=True,append_images=frames[1:],duration=50,loop=0,disposal=2,optimize=False);gif=Image.open(dest);assert gif.n_frames==80
    for part in (0,1):
        for j,view in enumerate(views):
            proof=Image.new('RGB',(1600,1080),(165,165,165));draw=ImageDraw.Draw(proof)
            for n in range(40):
                k=part*40+n;gif.seek(k);im=gif.convert('RGB').crop((j*w,48,(j+1)*w,h+48));im=ImageOps.contain(im,(160,235));x=n%10*160;y=n//10*270;proof.paste(im,(x+(160-im.width)//2,y+25));draw.text((x+4,y+5),str(k)+' | '+format(k/20,'.2f')+'s',fill=(8,8,8))
            proof.save(O/(view+'_decoded_'+str(part)+'.jpg'),quality=96)
    frames[40].save(O/(name+'_peak.jpg'),quality=96)
    print('Composed',dest.name,'80 frames / 4 seconds.')
