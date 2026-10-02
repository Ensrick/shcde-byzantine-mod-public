"""Compose actual strap renders and reuse the verified carrier cadence."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
HERE = Path(__file__).resolve().parent
OUT = HERE / 'out'
BG = (48,51,58)
FONT = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)


def composite(path):
    im = Image.open(path).convert('RGBA')
    bg = Image.new('RGBA',im.size,BG+(255,))
    bg.alpha_composite(im)
    return bg.convert('RGB')


def compare(stem, output):
    images = [composite(OUT / f'{tag}_{stem}.png') for tag in ('before','after')]
    w,h = images[0].size
    assert images[1].size == (w,h)
    sheet = Image.new('RGB',(w*2,h+28),BG)
    draw = ImageDraw.Draw(sheet)
    for i,im in enumerate(images):
        sheet.paste(im,(i*w,0))
        draw.text((i*w+12,h+3),('R17 strap','R18 - smooth, thick, dark brown')[i],font=FONT,fill='white')
    sheet.save(OUT / output)


def sheets():
    compare('strap_close_0','strap_comparison.png')
    compare('strap_close_180','strap_back_comparison.png')
    compare('view_45_draw_01','before_after.png')
    sheet = Image.new('RGB',(1440,468),BG)
    draw = ImageDraw.Draw(sheet)
    for i,(angle,label) in enumerate(zip((0,45,90,180),('front','three-quarter','side','back'))):
        sheet.paste(composite(OUT / f'after_view_{angle}_draw_01.png'),(360*i,0))
        draw.text((360*i+12,442),label,font=FONT,fill='white')
    sheet.save(OUT / 'turnaround.png')
    native = [Image.open(OUT / f'{tag}_game_draw_01.png').convert('RGBA') for tag in ('before','after')]
    boxes = [im.getbbox() for im in native]
    box = (min(b[0] for b in boxes)-6,min(b[1] for b in boxes)-6,
           max(b[2] for b in boxes)+6,max(b[3] for b in boxes)+6)
    w,h = box[2]-box[0],box[3]-box[1]
    sheet = Image.new('RGB',(w*8,h*5+55),BG)
    draw = ImageDraw.Draw(sheet)
    for i,tag in enumerate(('before','after')):
        im = composite(OUT / f'{tag}_game_draw_01.png').crop(box)
        sheet.paste(im,(i*w*4,0))
        sheet.paste(im.resize((w*4,h*4),Image.Resampling.NEAREST),(i*w*4,h+28))
        draw.text((i*w*4+8,h*5+30),f'{tag}: native / 4x',font=FONT,fill='white')
    sheet.save(OUT / 'native_comparison.png')


def clips_and_sheet():
    # Reuse the versioned R17 encoding recipe unchanged except for output names.
    source = HERE.parent / 'quiver_r17/compose.py'
    code = source.read_text().replace('sentinel_quiver_shoot_', 'sentinel_strap_shoot_')
    code = code.replace('_r17.gif','_r18.gif').replace('_r17.mp4','_r18.mp4')
    ns = {'__file__':str(HERE/'compose.py'),'__name__':'r18_cadence'}
    exec(compile(code,str(source),'exec'),ns)
    frames = json.loads((HERE.parent/'shot_r16/frames.json').read_text())['frames']
    ns['clips'](frames)
    sheet = Image.new('RGB',(1080,735),BG)
    draw = ImageDraw.Draw(sheet)
    small = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',13)
    for i,f in enumerate(frames):
        x,y = (i%6)*180,(i//6)*245
        im = composite(OUT / f'close_{f["block"]}_{f["phase"]:02}.png')
        sheet.paste(im.resize((180,220),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+7,y+221),f'{f["block"]} {f["phase"]}',font=small,fill='white')
    sheet.save(OUT / 'all_phases.png')


if __name__ == '__main__':
    sheets()
    if (OUT/'close_release_08.png').exists():
        clips_and_sheet()
