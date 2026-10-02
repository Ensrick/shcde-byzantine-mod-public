"""Read-only waveform review. Envelope peaks are evidence, not a listening verdict."""
from pathlib import Path
import wave,hashlib,json,struct
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
DOWNLOADS=Path('C:/Users/danjo/Downloads')
PACK=REPO/'runtime/preview/out/audio/SpearImpacts.dat'
canvas=Image.new('RGB',(1500,1350),'#fafafa');draw=ImageDraw.Draw(canvas)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
title=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',24)
def plot(index,label,data,rate):
    win=round(rate*.005);trim=data[:len(data)//win*win].reshape(-1,win)
    t=np.arange(len(trim))*.005
    env=np.sqrt(np.mean(trim**2,axis=1))
    x0=35+index%2*750;y0=120+index//2*244;W=680;H=170
    draw.text((x0,y0-26),label,font=font,fill='#222222')
    for value in [-1,0,1]:
        yy=y0+H/2-value*H*.45;draw.line((x0,yy,x0+W,yy),fill='#dddddd')
    n=len(trim)
    for j in range(n):
        xx=x0+j/(n-1)*W;draw.line((xx,y0+H/2-trim[j].min()*H*.45,xx,y0+H/2-trim[j].max()*H*.45),fill='#6195d0')
    draw.line([(x0+j/(n-1)*W,y0+H/2-v*H*.45) for j,v in enumerate(env)],fill='#db641e',width=2)
    for value in np.linspace(0,len(data)/rate,5):
        xx=x0+value/(len(data)/rate)*W;draw.text((xx-12,y0+H+3),f'{value:.2f}s',font=font,fill='#444444')
    return {'duration_seconds':len(data)/rate,'peak':float(abs(data).max()),'rms':float(np.sqrt(np.mean(data**2)))}
sources=sorted(DOWNLOADS.glob('wooden_spears*.wav'))
rows=[]
for i,p in enumerate(sources):
    with wave.open(str(p),'rb') as w:
        rate=w.getframerate();data=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').reshape(-1,w.getnchannels()).mean(axis=1)/32768
    report=plot(i,p.name,data,rate);report.update(source=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest());rows.append(report)
pack=PACK.read_bytes();offset=12
for i in range(struct.unpack_from('<I',pack,8)[0]):
    rate,count,nbytes=struct.unpack_from('<III',pack,offset);offset+=12
    data=np.frombuffer(pack[offset:offset+nbytes],dtype='<i2')/32768;offset+=nbytes
    rows.append(dict(clip=i+1,**plot(6+i,f'Installed crop {i+1}',data,rate)))
draw.text((35,20),'Spear sounds: six downloaded recordings and four installed crops',font=title,fill='#222222')
draw.text((35,58),'Blue: waveform bounds. Orange: 5 ms RMS envelope. Review only; peaks can belong to one impact.',font=font,fill='#444444')
canvas.save(HERE/'waveforms.png')
(HERE/'audio_probe.json').write_text(json.dumps({'source_files':rows[:6],'installed_clips':rows[6:],'pack_sha256':hashlib.sha256(pack).hexdigest(),'method':'5 ms RMS / min-max envelope; visual evidence only, no certified hit count'},indent=2))
print(json.dumps(rows))
