import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE/'out';BG=(48,51,58)
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',15)
def picture(p):
    im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,BG+(255,));bg.alpha_composite(im);return bg.convert('RGB')
def sheet():
    phases=(1,6,9,16,21,22,28,32)
    canvas=Image.new('RGB',(1440,464),BG);d=ImageDraw.Draw(canvas)
    for i,p in enumerate(phases):
        for j,view in enumerate(('close','side')):
            im=picture(OUT/f'{view}_shot_{p:02}.png');im.thumbnail((180,220))
            canvas.paste(im,(i*180+(180-im.width)//2,j*232))
            d.text((i*180+6,j*232+220),f'{view} {p}',font=FONT,fill='white')
    canvas.save(OUT/'proof_phases.png')
def clips():
    donor=json.loads((HERE/'donor.json').read_text());table=donor['shot_table']
    records={}
    for view in ('close','front','side','unobstructed','game'):
        if not (OUT/f'{view}_shot_01.png').exists():continue
        ims=[picture(OUT/f'{view}_shot_{p:02}.png') for p in range(1,33)]
        grouped=[]
        for p in table:
            if grouped and grouped[-1][0]==p:grouped[-1][1]+=50
            else:grouped.append([p,50])
        images=[ims[p-1] for p,d in grouped]
        dest=HERE/f'sentinel_border_shot_{view}_r20.gif'
        images[0].save(dest,save_all=True,append_images=images[1:],duration=[d for p,d in grouped],loop=0,disposal=2)
        seq=Image.open(dest);duration=0
        for i in range(seq.n_frames):seq.seek(i);duration+=seq.info['duration']
        assert duration==1950
        records[view]={'decoded_frames':seq.n_frames,'duration_ms':duration,'bytes':dest.stat().st_size,'size':seq.size}
    # One compact sheet for inspection of every actual motion phase.
    sheet=Image.new('RGB',(1440,880),BG);d=ImageDraw.Draw(sheet)
    for i,p in enumerate(range(1,33)):
        im=picture(OUT/f'close_shot_{p:02}.png');im.thumbnail((180,196))
        x,y=(i%8)*180,(i//8)*220;sheet.paste(im,(x+(180-im.width)//2,y));d.text((x+8,y+198),str(p),font=FONT,fill='white')
    sheet.save(OUT/'all_phases.png')
    # Fixed front and side views at retrieval, nock, draw and follow-through.
    proof=Image.new('RGB',(1600,520),BG);d=ImageDraw.Draw(proof)
    for row,view in enumerate(('front','side')):
        for col,p in enumerate((1,6,8,10,16,21,23,29)):
            im=picture(OUT/f'{view}_shot_{p:02}.png');im.thumbnail((200,234))
            x,y=col*200,row*260;proof.paste(im,(x+(200-im.width)//2,y))
            d.text((x+8,y+238),f'{view} {p}',font=FONT,fill='white')
    proof.save(OUT/'front_side_phases.png')
    (HERE/'media_audit.json').write_text(json.dumps(records,indent=2)+'\n')
    print('Source shot timing',len(table)*50,'ms')
if __name__=='__main__':
    import sys
    sheet() if 'sheet' in sys.argv else clips()
