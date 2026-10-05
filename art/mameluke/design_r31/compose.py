from PIL import Image,ImageDraw
from pathlib import Path
import json
H=Path(__file__).resolve().parent;out=Path(json.loads((H/'manifest.json').read_text())['review_directory']);files=[('Before: bright ivory','before_detail.png'),('Darker ivory, same woven cloth map','after_detail.png')];ims=[Image.open(out/f).convert('RGB') for _,f in files];w,h=ims[0].size;board=Image.new('RGB',(w*2,h+36),'#25272d');draw=ImageDraw.Draw(board)
for i,((label,_),im) in enumerate(zip(files,ims)):board.paste(im,(i*w,36));draw.text((i*w+12,12),label,fill='white')
board.save(out/'trouser_comparison.jpg',quality=94)
