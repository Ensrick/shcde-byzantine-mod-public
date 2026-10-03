"""Enlarge actual native lower-body pixels over the complete reviewed cycle."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE/'out';BG=(48,51,58)
def main():
    media=json.loads((HERE/'media_audit.json').read_text());view=media['views']['close'];files=sorted(OUT.glob('close_*.png'));frames=[]
    for p in files:
        im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,BG+(255,));bg.alpha_composite(im)
        frames.append(bg.convert('RGB').crop((65,255,255,390)).resize((570,405),Image.Resampling.LANCZOS))
    assert len(frames)==view['decoded_frames']
    dest=HERE/'sentinel_footwork_r26.gif';frames[0].save(dest,save_all=True,append_images=frames[1:],duration=view['durations_ms'],loop=0,disposal=2)
    gif=Image.open(dest);decoded=[];total=0;timestamps=[]
    for i in range(gif.n_frames):gif.seek(i);timestamps.append(total/1000);decoded.append(gif.convert('RGB'));total+=gif.info['duration']
    assert total==view['duration_ms'],'Coalesced GIF cadence changed'
    sheet=Image.new('RGB',(1420,125*((len(decoded)+7)//8)),BG);draw=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',12)
    for i,im in enumerate(decoded):
        im.thumbnail((177,105));x,y=(i%8)*177,(i//8)*125;sheet.paste(im,(x,y));draw.text((x+3,y+105),f"{timestamps[i]:.2f}s",font=font,fill='white')
    sheet.save(OUT/'decoded_footwork_complete.jpg')
    media['footwork_closeup']={'path':dest.name,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'decoded_frames':gif.n_frames,'decoded_times_s':timestamps,'duration_ms':total,'crop_from':'actual complete native quarter frames; equal adjacent crop pixels may coalesce with duration retained','crop_pixels':[65,255,255,390],'enlargement':3}
    (HERE/'media_audit.json').write_text(json.dumps(media,indent=2)+'\n');print('Footwork closeup',gif.n_frames,total)
if __name__=='__main__':main()
