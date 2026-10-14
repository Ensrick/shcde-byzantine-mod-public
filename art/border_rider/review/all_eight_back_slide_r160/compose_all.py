"""Only layout verified native pixels; full40-frame direction comparisons."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
O=Path(__file__).resolve().parent;R=O.parents[3];bank=json.loads((O/'native_bank.json').read_bytes())['bank'];assert len(bank)==8
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',14)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tile(row,f,kind,view):
    record=next(a for a in row['frames'] if (a['frame'],a['kind'],a['view'])==(f,kind,view));p=R/record['file'];assert sha(p)==record['sha256'];im=Image.open(p).convert('RGBA');return im
for kind,view,label in (('full','front_quarter','Full horse / front quarter'),('close','front_quarter','Rider / front quarter'),('close','rear','Rider / rear')):
    size=(320,520) if kind=='full' else (400,540);w,h=size;frames=[]
    for f in range(691,811,3):
        sheet=Image.new('RGB',(w*4,(h+48)*2),(165,165,165));draw=ImageDraw.Draw(sheet)
        for row in bank:
            i=row['index'];x=i%4*w;y=i//4*(h+48);im=tile(row,f,kind,view);assert im.size==size;sheet.paste(im,(x,y+48),im);draw.text((x+10,y+4),str(i+1)+'. '+row['label'],fill=(12,12,12),font=font)
            status='Approved lance motion' if row['approved_lance_motion'] else ('New carry for review' if row['numeric_carry_pass'] else 'Carry fit FAILED - diagnostic')
            draw.text((x+10,y+27),status,fill=(110,10,10) if 'FAILED' in status else (35,35,35),font=small)
        frames.append(sheet)
    name='eight_'+kind+'_'+view+'.gif';dest=O/name;assert not dest.exists();frames[0].save(dest,save_all=True,append_images=frames[1:],duration=100,loop=0,disposal=2,optimize=False)
    gif=Image.open(dest);assert gif.n_frames==40
    frames[20].save(O/('eight_'+kind+'_'+view+'_peak.jpg'),quality=96)
    if kind=='close':
        for row in bank:
            i=row['index'];proof=Image.new('RGB',(1600,1080),(165,165,165));d=ImageDraw.Draw(proof)
            for n in range(40):
                gif.seek(n);im=gif.convert('RGB').crop((i%4*w,i//4*(h+48)+48,(i%4+1)*w,(i//4+1)*(h+48)));im=ImageOps.contain(im,(160,235));x=n%10*160;y=n//10*270;proof.paste(im,(x+(160-im.width)//2,y+25));d.text((x+4,y+5),str(n)+' | '+format(n/10,'.1f')+'s',fill=(8,8,8))
            proof.save(O/('aim_'+str(i)+'_'+view+'_decoded.jpg'),quality=96)
    print('Composed',name,'all8 full draw/turn/release/recovery loops.')
