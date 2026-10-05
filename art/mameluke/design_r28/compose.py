from PIL import Image,ImageDraw
from pathlib import Path
import json
H=Path(__file__).resolve().parent;out=Path(json.loads((H/'manifest.json').read_text())['review_directory']);files=[('Front','front.png'),('Quarter','quarter.png'),('Side','side.png'),('Back and grip','rear.png')];ims=[Image.open(out/f).convert('RGB') for _,f in files];w,h=ims[0].size;board=Image.new('RGB',(w*2,(h+36)*2),'#25272d');draw=ImageDraw.Draw(board)
for i,((label,_),im) in enumerate(zip(files,ims)):
 x=(i%2)*w;y=(i//2)*(h+36);board.paste(im,(x,y+36));draw.text((x+12,y+12),label,fill='white')
board.save(out/'shield_angles.jpg',quality=94)
