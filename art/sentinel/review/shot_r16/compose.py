"""Pillow review GIFs and key-pose sheets; writes frame lists for native Blender VSE encoding."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
OUT=HERE/'out'
BG=(48,51,58)
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)

def composite(path):
    im=Image.open(path).convert('RGBA')
    bg=Image.new('RGBA',im.size,BG+(255,));bg.alpha_composite(im)
    return bg.convert('RGB')

def key_sheet():
    phases=[('draw',1,'Reach to quiver'),('draw',2,'Withdraw arrow'),('draw',4,'Nock'),
            ('draw',8,'Full draw'),('release',6,'Loose'),('release',8,'Recover')]
    sheet=Image.new('RGB',(720,3*340),BG)
    d=ImageDraw.Draw(sheet)
    for i,(block,p,label) in enumerate(phases):
        im=composite(OUT/f'key_threequarter_{block}_{p:02}.png').resize((252,308),Image.Resampling.LANCZOS)
        x=(i%2)*360+54;y=(i//2)*340
        sheet.paste(im,(x,y));d.text((x,y+308),label,font=FONT,fill='white')
    sheet.save(OUT/'key_poses.png')
    names=['front','side','threequarter','unobstructed']
    proof=Image.new('RGB',(4*360,468),BG)
    d=ImageDraw.Draw(proof)
    for i,label in enumerate(names):
        proof.paste(composite(OUT/f'key_{label}_draw_08.png'),(i*360,0))
        d.text((i*360+12,442),label,font=FONT,fill='white')
    proof.save(OUT/'full_draw_views.png')

def clips():
    data=json.loads((HERE/'frames.json').read_text())['frames']
    indices={(f['block'],f['phase']):i for i,f in enumerate(data)}
    order=[indices[('draw',p)] for p in [1]*4+[2]*3+[p for p in range(3,9) for _ in range(2)]]
    order += [indices[('aim',1)]]
    order += [indices[('release',p)] for p in [1,2,2,3,3,3,4,4,4,4,5,5,5,5,5,6,7,8,8,8,8,8,8]]
    update_order=[i for i in order for _ in range(3)]
    assert len(update_order)==129
    videos={}
    for view in ('close','game'):
        paths=[OUT/f'{view}_{f["block"]}_{f["phase"]:02}.png' for f in data]
        images=[composite(p) for p in paths]
        if view=='game':
            boxes=[Image.open(p).convert('RGBA').getbbox() for p in paths]
            box=(min(b[0] for b in boxes)-6,min(b[1] for b in boxes)-6,max(b[2] for b in boxes)+6,max(b[3] for b in boxes)+6)
            images=[im.crop(box).resize(((box[2]-box[0])*4,(box[3]-box[1])*4),Image.Resampling.NEAREST) for im in images]
            if images[0].width%2 or images[0].height%2: raise ValueError('encoder dimensions must be even')
        mp4_paths=[]
        for i,im in enumerate(images):
            p=OUT/f'encode_{view}_{i:02}.png';im.save(p);mp4_paths.append(str(p))
        # Aggregate repeated table entries, rounding absolute event boundaries.
        grouped=[]
        for i in order:
            if grouped and grouped[-1][0]==i:grouped[-1][1]+=75
            else:grouped.append([i,75])
        time=0;rounded=0;gif_frames=[];durations=[]
        for i,duration in grouped:
            time+=duration;next_rounded=round(time/10)*10
            gif_frames.append(images[i]);durations.append(next_rounded-rounded);rounded=next_rounded
        gif=HERE/f'sentinel_shoot_{view}_r16.gif'
        gif_frames[0].save(gif,save_all=True,append_images=gif_frames[1:],duration=durations,loop=0,disposal=2)
        videos[view]={'paths':[mp4_paths[i] for i in update_order], 'fps':40,'frames':129,'size':images[0].size,
                      'output':str(HERE/f'sentinel_shoot_{view}_r16.mp4'),'gif_duration_ms':sum(durations),
                      'gif_bytes':gif.stat().st_size}
    (HERE/'encoding.json').write_text(json.dumps(videos,indent=2))

if __name__=='__main__':
    key_sheet()
    if (OUT/'close_release_08.png').exists():clips()
