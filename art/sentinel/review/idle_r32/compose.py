"""Encode and decode full-cycle previews; inspect the decoded sheets."""
import json,hashlib,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE/'out';BG=(48,51,58)
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',13)
def picture(path):
    im=Image.open(path).convert('RGBA');bg=Image.new('RGBA',im.size,BG+(255,));bg.alpha_composite(im);return bg.convert('RGB')
def sheet(frames,labels,path,w=144,h=168,cols=10):
    im=Image.new('RGB',(w*cols,(h+23)*math.ceil(len(frames)/cols)),BG);draw=ImageDraw.Draw(im)
    for j,frame in enumerate(frames):
        frame=frame.copy();frame.thumbnail((w,h));x,y=j%cols*w,j//cols*(h+23);im.paste(frame,(x+(w-frame.width)//2,y));draw.text((x+3,y+h+2),labels[j],font=FONT,fill='white')
    im.save(path)
def main():
    receipt=json.loads((HERE/'preservation.json').read_text());records={}
    for view in ('front','left','right','rear','close','game'):
        files=sorted(OUT.glob(view+'_*.png'));assert len(files)==76,(view,len(files))
        frames=[picture(p) for p in files];indices=[int(p.stem.rsplit('_',1)[1])-1 for p in files]
        ticks=[round(j/60*100) for j in indices];durations=[10*(b-a) for a,b in zip(ticks,ticks[1:]+[253])]
        dest=HERE/f'sentinel_idle_{view}_r32.gif';frames[0].save(dest,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2)
        gif=Image.open(dest);decoded=[];decoded_times=[];total=0
        for i in range(gif.n_frames):
            gif.seek(i);decoded_times.append(total/1000);decoded.append(gif.convert('RGB'));total+=gif.info['duration']
        assert abs(total-2530)<10
        sheet(decoded,[f'{view} {t:.2f}s' for t in decoded_times],OUT/f'decoded_{view}_complete.jpg')
        records[view]={'path':dest.name,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'source_samples':len(files),'decoded_frames':len(decoded),'duration_ms':total,'decoded_times_s':decoded_times,'size':gif.size}
    proof=Image.new('RGB',(6*180,6*234),BG);draw=ImageDraw.Draw(proof)
    for row,view in enumerate(('front','left','right','rear','close','game')):
        files=sorted(OUT.glob(view+'_*.png'))
        for col,j in enumerate((0,15,30,45,60,75)):
            im=picture(files[j]);im.thumbnail((180,210));x,y=col*180,row*234;proof.paste(im,(x+(180-im.width)//2,y));draw.text((x+3,y+212),f'{view} {j/30:.2f}s',font=FONT,fill='white')
    proof.save(OUT/'fixed_views_cycle.jpg')
    write={'candidate_sha256':receipt['candidate_sha256'],'views':records,'coverage':'All native 30fps samples, endpoints included, decoded GIF cadence verified. Static decoded pixel review required; not live game playback.'}
    (HERE/'media_audit.json').write_text(json.dumps(write,indent=2)+'\n')
if __name__=='__main__':main()
