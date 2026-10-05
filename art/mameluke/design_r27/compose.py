"""Contact sheets only; no edits to generated texture or rendered model."""
from PIL import Image,ImageDraw
from pathlib import Path
import json
H=Path(__file__).resolve().parent;out=Path(json.loads((H/'manifest.json').read_text())['review_directory'])
for name,files in [('cloth_comparison',[('Before: turban','before_quarter.png'),('Lower, deeper woven cloth','after_quarter.png'),('Before: sash','before_sash.png'),('After: sash','after_sash.png')]),('helmet_angles',[('Front','after_front.png'),('Side','after_side.png'),('Back','after_rear.png')]),('team_comparison',[('Before blue','before_blue.png'),('After blue','after_blue.png')])]:
 ims=[Image.open(out/f).convert('RGB') for _,f in files]
 width=max(i.width for i in ims);height=max(i.height for i in ims);cols=2 if len(ims)==4 else len(ims);rows=(len(ims)+cols-1)//cols
 board=Image.new('RGB',(cols*width,rows*(height+36)),'#25272d');draw=ImageDraw.Draw(board)
 for i,((label,_),im) in enumerate(zip(files,ims)):
  x=(i%cols)*width;y=(i//cols)*(height+36);board.paste(im,(x,y+36));draw.text((x+12,y+12),label,fill='white')
 board.save(out/f'{name}.jpg',quality=94)
