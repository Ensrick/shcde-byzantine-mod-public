"""Layout only: all subject pixels come from native Cycles renders."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont
O=Path('D:/CodexArt/shcde-mameluke-design/design_r57')
if len(sys.argv)>1:O=Path(sys.argv[1])
AIMS=('forward','front_right','right','rear_right','rear','rear_left','left','front_left')
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',14)

def layout(paths, size, title):
    w,h=size
    sheet=Image.new('RGB',(4*w,2*(h+28)+48),(35,38,42))
    d=ImageDraw.Draw(sheet);d.text((14,10),title,font=font,fill='white')
    for j,(name,path) in enumerate(zip(AIMS,paths)):
        im=Image.open(path).convert('RGBA')
        bg=Image.new('RGBA',im.size,(208,210,212,255));bg.alpha_composite(im)
        bg=bg.convert('RGB').resize(size,Image.Resampling.LANCZOS)
        x=(j%4)*w;y=48+(j//4)*(h+28)
        sheet.paste(bg,(x,y));d.text((x+8,y+h+3),name.replace('_',' '),font=small,fill='white')
    return sheet

for mode in ('stationary','riding'):
    for view in ('game','side'):
        paths=[O/'probe'/f'{mode}_{name}_{view}.png' for name in AIMS]
        if all(p.exists() for p in paths):
            layout(paths,(320,320),f'Mameluke — {mode}, full draw, {view} view — 3D review').save(O/f'{mode}_{view}_eight_aims.jpg',quality=94)
    frames=[]
    for i in range(0,120,3):
        paths=[O/'frames'/mode/name/f'{i:03d}.png' for name in AIMS]
        if not all(p.exists() for p in paths):break
        frames.append(layout(paths,(256,256),f'Mameluke — {mode}, eight aims — complete 4-second shot'))
    if len(frames)==40:
        frames[0].save(O/f'mameluke_{mode}_eight_aims.gif',save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=False)
    for name in AIMS:
        paths=[O/'frames'/mode/name/f'{i:03d}.png' for i in range(0,120,3)]
        if all(p.exists() for p in paths):
            single=[]
            for path in paths:
                im=Image.open(path).convert('RGBA')
                bg=Image.new('RGBA',im.size,(208,210,212,255));bg.alpha_composite(im);single.append(bg.convert('RGB'))
            single[0].save(O/f'{mode}_{name}.gif',save_all=True,append_images=single[1:],duration=100,loop=0,optimize=False)
            phases=(0,18,36,54,63,81,99,117)
            sheet=Image.new('RGB',(4*256,2*284+48),(35,38,42));draw=ImageDraw.Draw(sheet)
            draw.text((14,10),f'{mode}, {name.replace("_"," ")} — windup, draw, release, recovery',font=font,fill='white')
            for j,i in enumerate(phases):
                tile=single[i//3].resize((256,256),Image.Resampling.LANCZOS)
                px=(j%4)*256;py=48+(j//4)*284;sheet.paste(tile,(px,py))
                draw.text((px+8,py+259),f'{i/30:.2f} s',font=small,fill='white')
            sheet.save(O/f'{mode}_{name}_action.jpg',quality=94)
print('Prepared native-render review layouts.')
