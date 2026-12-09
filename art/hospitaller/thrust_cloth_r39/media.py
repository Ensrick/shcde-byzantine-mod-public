"""Finish a looping cloth review from matched native RGB passes."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BG = (36, 40, 42)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--render', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--receipt', type=Path, required=True)
    p.add_argument('--palette', type=Path, required=True)
    p.add_argument('--sheets', type=Path, required=True)
    p.add_argument('--clothed-only', action='store_true')
    a = p.parse_args()
    report = json.loads((a.render/'render.json').read_text())
    assert report['engine'] == 'CYCLES' and not report['live_physics']
    assert digest(a.palette) == 'b75f8ed4d0b9e99d7efbf002212c967abe9511d6e365487d647ff78fb7c55321'
    team = np.array(json.loads(a.palette.read_text())['colours'][1]['rgb'])
    views = report['views']
    assert report['states'] in (['clothed'], ['clothed', 'bare'])
    states = ['clothed'] if a.clothed_only else report['states']
    frames = report['frames']
    assert frames[0] == 121 and frames[-1] == 193 and len(frames) >= 19
    labels = {'game': 'Game', 'right': 'Side', 'rear': 'Rear', 'left': 'Left side',
              'quarter': 'Left three-quarter'}
    assert views and len(set(views)) == len(views) and set(views) <= labels.keys()
    width, height = report['dimensions']
    panels = {}
    crops = {}
    for view in views:
        boxes = []
        for state in states:
            for index in range(len(frames)):
                with Image.open(a.render/f'neutral_{state}_{view}_{index:03d}.png') as source:
                    neutral = np.array(source.convert('RGBA'))
                with Image.open(a.render/f'mask_{state}_{view}_{index:03d}.png') as source:
                    mask = np.asarray(source.convert('RGBA'))
                assert neutral.shape == mask.shape == (height, width, 4)
                assert np.array_equal(neutral[:,:,3], mask[:,:,3])
                y,x = np.nonzero(neutral[:,:,3])
                assert len(x) > 1000 and min(x.min(),y.min(),width-1-x.max(),height-1-y.max())>2
                boxes.append((int(x.min()),int(y.min()),int(x.max())+1,int(y.max())+1))
                amount = mask[:,:,:1]/255.
                neutral[:,:,:3] = np.rint(neutral[:,:,:3]*(1.-amount+amount*team)).clip(0,255).astype('uint8')
                panel = Image.new('RGBA', (width,height), (*BG,255))
                panel.alpha_composite(Image.fromarray(neutral))
                panels[state,view,index] = panel.convert('RGB')
        crops[view] = (min(b[0] for b in boxes)-2,min(b[1] for b in boxes)-2,
                       max(b[2] for b in boxes)+2,max(b[3] for b in boxes)+2)
    panel_width = max(box[2]-box[0] for box in crops.values())+18
    panel_height = max(box[3]-box[1] for box in crops.values())+14
    font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 15)
    animation = []
    for index in range(len(frames)):
        page = Image.new('RGB', (len(states)*panel_width,len(views)*(panel_height+26)), BG)
        draw = ImageDraw.Draw(page)
        for row,view in enumerate(views):
            for column,state in enumerate(states):
                panel = panels[state,view,index].crop(crops[view])
                x,y = column*panel_width,row*(panel_height+26)
                page.paste(panel,(x+(panel_width-panel.width)//2,y+26))
                angle = labels[view]
                outfit = 'with cloth' if state=='clothed' else 'without cloth'
                label = angle if len(states) == 1 else f'{angle}: {outfit}'
                draw.text((x+8,y+5),label,font=font,fill='#e9ebec')
        animation.append(page)
    palette = Image.new('RGB', (animation[0].width,animation[0].height*5))
    for index,at in enumerate(np.linspace(0,len(frames)-1,5,dtype=int)):
        palette.paste(animation[at],(0,index*animation[0].height))
    palette = palette.quantize(colors=256)
    ticks = np.rint((np.array(frames)-frames[0])*100/report['fps']).astype(int)*10
    durations = [*np.diff(ticks).tolist(), int(ticks[-1]-ticks[-2])]
    assert min(durations)>0
    gifs = [page.quantize(palette=palette,dither=Image.Dither.NONE) for page in animation]
    gifs[0].save(a.out,save_all=True,append_images=gifs[1:],duration=durations,loop=0,disposal=2,optimize=False)
    with Image.open(a.out) as decoded:
        assert decoded.n_frames == len(frames)
        for index in range(len(frames)):
            decoded.seek(index)
            assert decoded.info['duration'] == durations[index]
            assert np.abs(np.asarray(decoded.convert('RGB'),dtype=np.int16)
                          -np.asarray(animation[index],dtype=np.int16)).mean() < 3
    a.sheets.mkdir(parents=True, exist_ok=False)
    sheets = {}
    for view in views:
        scale = .8
        box = crops[view]
        w = round((box[2]-box[0])*scale)
        h = round((box[3]-box[1])*scale)
        rows = (len(frames)+4)//5
        sheet = Image.new('RGB',(5*(w+8),rows*(h+23)),BG)
        draw = ImageDraw.Draw(sheet)
        for index, phase in enumerate(frames):
            x,y = (index%5)*(w+8),(index//5)*(h+23)
            panel = panels['clothed',view,index].crop(box).resize((w,h),Image.Resampling.LANCZOS)
            sheet.paste(panel,(x,y+22))
            draw.text((x+5,y+3),str(phase),font=font,fill='#e9ebec')
        path = a.sheets/(view+'.png')
        sheet.save(path)
        with Image.open(path) as check:
            check.verify()
        sheets[view] = dict(path=str(path),sha256=digest(path))
    a.receipt.write_text(json.dumps(dict(candidate_sha256=report['candidate_sha256'],
        gif=str(a.out), gif_sha256=digest(a.out), frames=frames, frame_durations_ms=durations,
        views=views, states=states, crops=crops, sheets=sheets,
        native_team_palette_sha256=digest(a.palette)),
        indent=2)+'\n',encoding='utf-8')
    print('Verified comparison GIF', len(frames), a.out.stat().st_size)


if __name__ == '__main__':
    main()
