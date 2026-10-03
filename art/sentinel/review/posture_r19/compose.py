"""Compose real R19 Blender renders in the existing Archer carrier cadence."""
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
OUT=HERE/'out';BG=(48,51,58)
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
def composite(path):
    im=Image.open(path).convert('RGBA');bg=Image.new('RGBA',im.size,BG+(255,))
    bg.alpha_composite(im);return bg.convert('RGB')
def sheets(fs):
    views=('front','side','threequarter')
    sheet=Image.new('RGB',(1080,936),BG);draw=ImageDraw.Draw(sheet)
    for row,version in enumerate(('before_matched','after')):
        for col,view in enumerate(views):
            im=composite(OUT/f'{version}_{view}_draw_04.png')
            sheet.paste(im,(col*360,row*468))
            draw.text((col*360+12,row*468+443),f'{"Before" if row==0 else "Corrected"} - {view}',font=FONT,fill='white')
    sheet.save(OUT/'before_after.png')
    sheet=Image.new('RGB',(1080,735),BG);draw=ImageDraw.Draw(sheet)
    for i,f in enumerate(fs):
        x,y=(i%6)*180,(i//6)*245
        im=composite(OUT/f'close_{f["block"]}_{f["phase"]:02}.png')
        sheet.paste(im.resize((180,220),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+7,y+222),f'{f["block"]} {f["phase"]}',font=FONT,fill='white')
    sheet.save(OUT/'all_phases.png')
def clips(fs):
    indexed={(f['block'],f['phase']):i for i,f in enumerate(fs)}
    order=[indexed[('draw',p)] for p in [1]*4+[2]*3+[p for p in range(3,9) for _ in range(2)]]
    order+=[indexed[('aim',1)]]
    order+=[indexed[('release',p)] for p in [1,2,2,3,3,3,4,4,4,4,5,5,5,5,5,6,7,8,8,8,8,8,8]]
    updates=[i for i in order for _ in range(3)];assert len(updates)==129
    videos={}
    for view in ('close','front','side','unobstructed','game'):
        paths=[OUT/f'{view}_{f["block"]}_{f["phase"]:02}.png' for f in fs]
        images=[composite(p) for p in paths]
        if view=='game':
            boxes=[Image.open(p).convert('RGBA').getbbox() for p in paths]
            box=(min(b[0] for b in boxes)-6,min(b[1] for b in boxes)-6,max(b[2] for b in boxes)+6,max(b[3] for b in boxes)+6)
            images=[im.crop(box).resize(((box[2]-box[0])*4,(box[3]-box[1])*4),Image.Resampling.NEAREST) for im in images]
        assert images[0].width%2==0 and images[0].height%2==0
        pngs=[]
        for i,im in enumerate(images):
            path=OUT/f'encode_{view}_{i:02}.png';im.save(path);pngs.append(str(path))
        grouped=[]
        for i in order:
            if grouped and grouped[-1][0]==i:grouped[-1][1]+=75
            else:grouped.append([i,75])
        time=rounded=0;gif_frames=[];durations=[]
        for i,duration in grouped:
            time+=duration;next_rounded=round(time/10)*10
            gif_frames.append(images[i]);durations.append(next_rounded-rounded);rounded=next_rounded
        gif=HERE/f'sentinel_posture_shoot_{view}_r19.gif'
        gif_frames[0].save(gif,save_all=True,append_images=gif_frames[1:],duration=durations,loop=0,disposal=2)
        videos[view]={'paths':[pngs[i] for i in updates],'fps':40,'frames':129,'size':images[0].size,
            'output':str(HERE/f'sentinel_posture_shoot_{view}_r19.mp4'),'gif_duration_ms':sum(durations),'gif_bytes':gif.stat().st_size}
    (HERE/'encoding.json').write_text(json.dumps(videos,indent=2)+'\n')
    verification={}
    for view,record in videos.items():
        path=HERE/f'sentinel_posture_shoot_{view}_r19.gif'
        im=Image.open(path);duration=0
        for i in range(im.n_frames):im.seek(i);duration+=im.info.get('duration',0)
        assert duration==record['gif_duration_ms']==3220
        verification[view]={'decoded_frames':im.n_frames,'duration_ms':duration,'bytes':path.stat().st_size}
    (HERE/'media_audit.json').write_text(json.dumps(verification,indent=2)+'\n')
if __name__=='__main__':
    fs=json.loads((HERE/'frames.json').read_text())['frames'];sheets(fs);clips(fs)
