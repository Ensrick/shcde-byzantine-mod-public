"""Preview runtime pose-order corrections using unchanged approved atlas pixels."""
from pathlib import Path
import csv,math,re,json,struct
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];OUT=HERE/'out';OUT.mkdir(exist_ok=True)
ROOT=REPO/'runtime/preview/out/units/Hoplite/variants/plain_clean'
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
class Atlas:
    def __init__(self,name):
        self.root=ROOT/name;self.rows={int(r['slot']):r for r in csv.DictReader((self.root/'frames.tsv').open(),delimiter='\t') if r['alt']=='0'};self.pages={}
    def put(self,im,slot,pivot):
        r=self.rows[slot];page=int(r['page'])
        if page not in self.pages:
            self.pages[page]=(Image.open(self.root/f'page{page}.png').convert('RGBA'),Image.open(self.root/f'page{page}_m.png').convert('RGBA'))
        x,y,w,h=[int(r[n]) for n in ['x','y','w','h']];a,mask=self.pages[page];y=a.height-y-h;box=(x,y,x+w,y+h)
        crop=a.crop(box);p=np.array(crop);m=np.array(mask.crop(box))[:,:,0]/255
        tint=np.array([.78,.17,.12]);p[:,:,:3]=(p[:,:,:3]*(1-m[:,:,None])+p[:,:,:3]*tint*m[:,:,None]).astype('uint8');crop=Image.fromarray(p)
        scale=3;crop=crop.resize((w*scale,h*scale),Image.Resampling.NEAREST)
        px=float(r['pivot_x'])*w*scale;py=(1-float(r['pivot_y']))*h*scale
        im.paste(crop,(round(pivot[0]-px),round(pivot[1]-py)),crop)
body=Atlas('body_pikeman');run=Atlas('body_pikeman_run')
def frame(title,before,after,track_before=body,track_after=body):
    im=Image.new('RGB',(680,480),(46,49,53));d=ImageDraw.Draw(im);d.text((16,12),title,font=FONT,fill='white')
    for x,label,track,slot in [(165,'Before',track_before,before),(505,'Corrected playback',track_after,after)]:
        d.line((x-130,433,x+130,433),fill=(100,105,110));track.put(im,slot,(x,433));d.text((x-100,450),label,font=FONT,fill='white')
    return im
def save(name,frames,durations):frames[0].save(OUT/name,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2)
src=(REPO/'runtime/preview/src/HopliteMeleeSequence.cs').read_text()
tables={name:[int(n) for n in re.search(name+r' = \{ ([^}]+)',src)[1].replace(' ','').split(',')] for name in ['Jab','Overhead']}
for name,old in [('Jab',[2,3,4,4,3,2,1]),('Overhead',[5,6,6,7,7,8,8,8,8,8,8,3,2,1,1])]:
    frames=[frame(name+' / existing approved poses',354+(a-1)*8+2,354+(b-1)*8+2) for a,b in zip(old,tables[name])]
    save(name.lower()+'.gif',frames,[70 if i%2==0 else 80 for i in range(len(frames))]);frames[3].save(OUT/(name.lower()+'_contact.png'))
for label,interval,after_track in [('slow_formation',5,body),('normal_travel',3,run)]:
    frames=[]
    for tick in range(0,160,2):
        before=(tick%36)*16//36;after=(tick//interval)%16
        frames.append(frame(label.replace('_',' ')+' / same ground movement',(before*8+2),(after*8+2),run,after_track))
    save(label+'.gif',frames,50)
data=(REPO/'runtime/preview/out/audio/SpearImpacts.dat').read_bytes();count=struct.unpack_from('<I',data,8)[0];offset=12
sheet=Image.new('RGB',(1280,math.ceil(count/4)*180+70),'white');d=ImageDraw.Draw(sheet);d.text((16,15),'Six recordings / sixteen isolated impact crops (5 ms waveform envelope)',font=FONT,fill='black')
for i in range(count):
    rate,n,size=struct.unpack_from('<III',data,offset);offset+=12;p=np.frombuffer(data[offset:offset+size],dtype='<i2')/32768;offset+=size
    q=p[:len(p)//240*240].reshape(-1,240);x0=20+(i%4)*320;y0=100+(i//4)*180
    d.text((x0,y0-30),f'Hit {i+1}: {len(p)/rate:.3f}s',font=FONT,fill='black')
    d.line((x0,y0+50,x0+280,y0+50),fill='#cccccc')
    for k in range(len(q)):
        x=x0+k/max(1,len(q)-1)*280;d.line((x,y0+50-q[k].min()*65,x,y0+50-q[k].max()*65),fill='#477cb6')
sheet.save(OUT/'sound_crops.png');print('Playback GIFs and sound-crop proof saved',flush=True)
