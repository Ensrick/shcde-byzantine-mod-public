"""Supplement the whole action with enlarged actual-native placement pixels."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE/'out';BG=(48,51,58)
def main():
    receipt=json.loads((HERE/'preservation.json').read_text());media=json.loads((HERE/'media_audit.json').read_text());times=receipt['phase_times_s']
    files=[p for p in sorted(OUT.glob('close_*.png')) if times[4]<=(int(p.stem.rsplit('_',1)[1])-1)/60<=times[12]]
    frames=[];indices=[]
    for p in files:
        im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,BG+(255,));bg.alpha_composite(im)
        frames.append(bg.convert('RGB').crop((110,90,330,265)).resize((660,525),Image.Resampling.LANCZOS));indices.append(int(p.stem.rsplit('_',1)[1])-1)
    assert len(frames)>15
    ticks=[round(i/60*100) for i in indices];durations=[10*(b-a) for a,b in zip(ticks,ticks[1:]+[ticks[-1]+4])]
    dest=HERE/'sentinel_arrow_placement_r24.gif';frames[0].save(dest,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2)
    gif=Image.open(dest);decoded=[];total=0
    for i in range(gif.n_frames):gif.seek(i);decoded.append(gif.convert('RGB'));total+=gif.info['duration']
    assert len(decoded)==len(files)
    sheet=Image.new('RGB',(1320,195*((len(decoded)+5)//6)),BG);draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',13)
    for i,im in enumerate(decoded):
        im.thumbnail((220,175));x,y=(i%6)*220,(i//6)*195;sheet.paste(im,(x,y));draw.text((x+6,y+176),f'{indices[i]/60:.2f}s',font=font,fill='white')
    sheet.save(OUT/'decoded_placement_complete.jpg')
    media['placement_closeup']={'path':dest.name,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'decoded_frames':gif.n_frames,'duration_ms':total,'native_indices':indices,'crop_from':'actual native quarter frames','crop_pixels':[110,90,330,265],'enlargement':3}
    (HERE/'media_audit.json').write_text(json.dumps(media,indent=2)+'\n')
    print('Placement closeup',len(files),total)
if __name__=='__main__':main()
