from pathlib import Path
from PIL import Image,ImageDraw
root=Path(__file__).resolve().parent
source=root.parents[2]/'reference_workflow/renderer/output/kaykit_twohand_chop/frames/2H_Melee_Attack_Chop'
paths=sorted(source.glob('quarter_*.png'));assert len(paths)==21
out=Image.new('RGB',(2100,975),(25,28,33));draw=ImageDraw.Draw(out)
for i,p in enumerate(paths):
 x=i%7*300;y=i//7*325
 with Image.open(p) as im:out.paste(im.convert('RGB').resize((300,300)),(x,y+25))
 draw.text((x+8,y+6),f'Original KayKit chop sample {i}/20',fill=(235,235,235))
out.save(root/'original_source_whole_action.jpg',quality=92)
