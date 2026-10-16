from pathlib import Path
from PIL import Image,ImageDraw
import json
H=Path(__file__).resolve().parent;O=Path(json.loads((H/'TASK.json').read_text())['output']);S=O.parent/'design_r114/review'
sheet=Image.new('RGB',(7*320,2*350),(35,40,48));d=ImageDraw.Draw(sheet)
for row,case in enumerate(['scale_stationary','scale_riding']):
 for aim in range(1,8):
  p=S/f'{case}_{aim}_lance_back_proof.jpg';im=Image.open(p).convert('RGB');im=im.crop((170,150,470,450)).resize((320,320));sheet.paste(im,((aim-1)*320,row*350+25));d.text(((aim-1)*320+8,row*350+6),f'{case} aim {aim}',fill='white')
sheet.save(O/'baseline_back_directions.jpg',quality=94)
