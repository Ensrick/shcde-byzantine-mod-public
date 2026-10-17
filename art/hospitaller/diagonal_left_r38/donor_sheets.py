"""Inspect every original reference sample, not only the GIF's first frame."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path('C:/CodexArtReviews/hospitaller-diagonal-left-r38/donor')
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
with Image.open(ROOT/'1H_Melee_Attack_Slice_Diagonal_multiview.gif') as source:
    assert source.size==(480,852) and source.n_frames==13
    for view,x in (('front',0),('right',240)):
        sheet=Image.new('RGB',(1200,780),(24,27,30))
        draw=ImageDraw.Draw(sheet)
        for index in range(13):
            source.seek(index)
            cell_x,cell_y=(index%5)*240,(index//5)*260
            sheet.paste(source.convert('RGB').crop((x,84,x+240,324)),(cell_x,cell_y+20))
            draw.text((cell_x+5,cell_y+1),f'{view} | sample{index}/12',font=font,fill='#eceff0')
        sheet.save(ROOT/f'complete_{view}.png')
