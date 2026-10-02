"""Matched posture review sheets; original Cycles images remain untouched."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
OUT=Path(__file__).resolve().parents[2]/'review/upright_selected_r34'
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
BG=(45,48,52,255)


def sheet(name, entries, columns, size):
    tiles=[]
    for file,label in entries:
        im=Image.open(OUT/file).convert('RGBA').resize(size,Image.Resampling.LANCZOS)
        tile=Image.new('RGBA',(im.width,im.height+36),BG);tile.alpha_composite(im)
        ImageDraw.Draw(tile).text((10,im.height+4),label,font=FONT,fill='white');tiles.append(tile)
    w,h=tiles[0].size;out=Image.new('RGBA',(w*columns,h*((len(tiles)+columns-1)//columns)),BG)
    for i,tile in enumerate(tiles):out.alpha_composite(tile,((i%columns)*w,(i//columns)*h))
    out.convert('RGB').save(OUT/(name+'.jpg'),quality=95)


sheet('before_after',[(f'{s}_left.png',label) for s,label in [('before','Before: selected stance'),('after','After: sitting upright')]],2,(576,576))
sheet('close_angles',[(f'{s}_{v}.png',f'{s.title()}: {v.title()}') for v in ('front','left','right','threequarter') for s in ('before','after')],2,(432,432))
sheet('eight_facings',[(f'{s}_facing{i}.png',f'{s.title()} / view {i}') for i in range(8) for s in ('before','after')],4,(288,288))
print('R34 posture review sheets ready.')
