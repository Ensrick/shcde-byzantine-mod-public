"""Static relaxed/selected pose comparisons from untouched Cycles outputs."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).resolve().parents[2]/'review/selected_stance_r33'
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
BG=(45,48,52,255)


def sheet(name,entries,columns,size=None):
    tiles=[]
    for file,label in entries:
        im=Image.open(OUT/file).convert('RGBA')
        if size:im=im.resize(size,Image.Resampling.LANCZOS)
        tile=Image.new('RGBA',(im.width,im.height+36),BG);tile.alpha_composite(im)
        ImageDraw.Draw(tile).text((10,im.height+4),label,font=FONT,fill='white');tiles.append(tile)
    w,h=tiles[0].size;out=Image.new('RGBA',(w*columns,h*((len(tiles)+columns-1)//columns)),BG)
    for i,tile in enumerate(tiles):out.alpha_composite(tile,((i%columns)*w,(i//columns)*h))
    out.convert('RGB').save(OUT/(name+'.jpg'),quality=95)


sheet('relaxed_selected',[('relaxed_threequarter.png','Unselected: relaxed idle'),('selected_threequarter.png','Selected: attentive stance')],2)
sheet('close_angles',[(f'{state}_{v}.png',f'{state.title()}: {v.title()}') for v in ('front','left','right','threequarter') for state in ('relaxed','selected')],2,(432,432))
sheet('eight_facings',[(f'{state}_facing{i}.png',f'{state.title()} / view {i}') for i in range(8) for state in ('relaxed','selected')],4,(288,288))
print('R33 matched pose and eight-facing sheets ready.')
