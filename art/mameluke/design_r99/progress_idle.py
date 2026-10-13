"""Completed game-view loop for interim review; final paired views follow."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent
rows=[r for r in json.loads((H/'idle_loop_progress.json').read_text())['images'] if r['view']=='game']
assert [r['frame'] for r in rows]==list(range(1,145,2))
seq=[];sheet=Image.new('RGB',(1344,1746),(35,38,44));draw=ImageDraw.Draw(sheet)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',12)
for i,row in enumerate(rows):
 image=Image.open(row['path']).convert('RGBA');panel=Image.new('RGB',image.size,(35,38,44));panel.paste(image,mask=image.getchannel('A'));seq.append(panel)
 thumb=panel.copy();thumb.thumbnail((168,168));x=(i%8)*168;y=(i//8)*194;sheet.paste(thumb,(x,y));draw.text((x+5,y+172),'f '+str(int(row['frame'])),font=font,fill=(220,223,230))
sheet.save(H/'_work/idle_game_current_phases.jpg',quality=95)
atlas=Image.new('RGB',(420,420*len(seq)))
for i,panel in enumerate(seq):atlas.paste(panel,(0,i*420))
palette=atlas.quantize(colors=224,method=Image.Quantize.MEDIANCUT)
encoded=[frame.quantize(palette=palette,dither=Image.Dither.NONE) for frame in seq]
dest=H/'_work/idle_game_preview.gif';assert not dest.exists()
encoded[0].save(dest,save_all=True,append_images=encoded[1:],duration=50,loop=0,optimize=False,disposal=2)
print(dest)
