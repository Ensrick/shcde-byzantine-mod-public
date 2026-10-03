"""Encode the exact source review cadence and aspect-preserving proof sheets."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE/'out';BG=(48,51,58)
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
def picture(path):
    im=Image.open(path).convert('RGBA');bg=Image.new('RGBA',im.size,BG+(255,));bg.alpha_composite(im);return bg.convert('RGB')
def main():
    table=json.loads((HERE.parent/'border_shot_r20/donor.json').read_text())['shot_table'];records={}
    for view in ('close','front','side','unobstructed','game'):
        images=[picture(OUT/f'{view}_shot_{p:02}.png') for p in range(1,33)];group=[]
        for p in table:
            if group and group[-1][0]==p:group[-1][1]+=50
            else:group.append([p,50])
        dest=HERE/f'sentinel_body_bow_{view}_r21.gif'
        frames=[images[p-1] for p,d in group]
        frames[0].save(dest,save_all=True,append_images=frames[1:],duration=[d for p,d in group],loop=0,disposal=2)
        gif=Image.open(dest);duration=0
        for i in range(gif.n_frames):gif.seek(i);duration+=gif.info['duration']
        assert duration==1950
        records[view]={'duration_ms':duration,'decoded_frames':gif.n_frames,'size':gif.size,'bytes':dest.stat().st_size,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()}
    sheet=Image.new('RGB',(1440,880),BG);draw=ImageDraw.Draw(sheet)
    for i,phase in enumerate(range(1,33)):
        im=picture(OUT/f'close_shot_{phase:02}.png');im.thumbnail((180,196));x,y=(i%8)*180,(i//8)*220
        sheet.paste(im,(x+(180-im.width)//2,y));draw.text((x+8,y+198),str(phase),font=FONT,fill='white')
    sheet.save(OUT/'all_phases.png')
    proof=Image.new('RGB',(1600,520),BG);draw=ImageDraw.Draw(proof)
    for row,view in enumerate(('front','side')):
        for col,p in enumerate((1,6,8,10,16,21,23,29)):
            im=picture(OUT/f'{view}_shot_{p:02}.png');im.thumbnail((200,234));x,y=col*200,row*260
            proof.paste(im,(x+(200-im.width)//2,y));draw.text((x+8,y+238),f'{view} {p}',font=FONT,fill='white')
    proof.save(OUT/'front_side_phases.png')
    compare=Image.new('RGB',(1260,1010),BG);draw=ImageDraw.Draw(compare)
    for row,name in enumerate(('border_shot_r20','body_bow_r21')):
        for col,phase in enumerate((1,16,21)):
            im=picture(HERE.parent/name/'out'/f'close_shot_{phase:02}.png');compare.paste(im,(col*420,row*505))
            draw.text((col*420+10,row*505+480),f'{"Before" if row==0 else "R21"} phase {phase}',font=FONT,fill='white')
    compare.save(OUT/'before_after.png')
    # Inspect the actual encoded cycle as well as original PNGs.
    gif=Image.open(HERE/'sentinel_body_bow_close_r21.gif');decoded=Image.new('RGB',(1440,880),BG);draw=ImageDraw.Draw(decoded)
    for i in range(gif.n_frames):
        gif.seek(i);im=gif.convert('RGB');im.thumbnail((180,196));x,y=(i%8)*180,(i//8)*220
        decoded.paste(im,(x+(180-im.width)//2,y));draw.text((x+8,y+198),f'GIF {i+1}',font=FONT,fill='white')
    decoded.save(OUT/'decoded_gif_phases.png')
    (HERE/'media_audit.json').write_text(json.dumps(records,indent=2)+'\n')
    print('R21 media encoded: five loops, each 1950 ms.')
if __name__=='__main__':main()
