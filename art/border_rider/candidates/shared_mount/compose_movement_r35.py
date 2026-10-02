"""Loop the 32 actual Cycles gait samples without cropping the horse."""
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).resolve().parents[2]/'review/movement_full_horse_r35'
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
BG=(45,48,52,255)
report=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'))
assert not report['probe'] and len(report['checks'])==32
for view in ('side','game'):
    frames=[]
    for k in range(32):
        im=Image.open(OUT/'frames'/view/f'{k:02d}.png').convert('RGBA')
        tile=Image.new('RGBA',(512,548),BG);tile.alpha_composite(im)
        ImageDraw.Draw(tile).text((10,517),f'Riding / {view} view - 0.8 s cycle',font=FONT,fill='white')
        frames.append(tile.convert('RGB'))
    # GIF has 10 ms resolution: alternate 20/30 ms, total exactly 800 ms.
    frames[0].save(OUT/f'border_rider_riding_{view}_r35.gif',save_all=True,
                   append_images=frames[1:],duration=[20 if k%2==0 else 30 for k in range(32)],loop=0,optimize=False,disposal=2)
    sheet=Image.new('RGB',(1024,1096),BG[:3])
    for i,k in enumerate((0,8,16,24)):sheet.paste(frames[k],((i%2)*512,(i//2)*548))
    sheet.save(OUT/f'{view}_keyframes.jpg',quality=95)
    # Six rows, needed to keep all 32 phases; no frame may be silently omitted.
    all_phases=Image.new('RGB',(1536,1764),BG[:3])
    for k,im in enumerate(frames):
        cell=Image.new('RGB',(256,294),BG[:3]);cell.paste(im.resize((256,274),Image.Resampling.LANCZOS))
        ImageDraw.Draw(cell).text((8,272),f'Phase {k}',font=FONT,fill='white')
        all_phases.paste(cell,((k%6)*256,(k//6)*294))
    all_phases.save(OUT/f'{view}_all_phases.jpg',quality=95)
    print(view,'GIF bytes',(OUT/f'border_rider_riding_{view}_r35.gif').stat().st_size)
