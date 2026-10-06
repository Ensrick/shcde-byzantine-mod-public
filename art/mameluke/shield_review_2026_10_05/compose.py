"""Arrange native shield renders, without altering their colours or detail."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent
receipt=json.loads((H/'render_receipt.json').read_text())
out=Path(receipt['views'][0]['path']).parent
labels={'warm':'Warm steel','blue_grey':'Blue-grey','ruddy':'Dark ruddy red','brass':'Desaturated brass','charcoal':'Charcoal black'}
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',32)
board=Image.new('RGB',(3000,1360),'#26282d');draw=ImageDraw.Draw(board)
for v in receipt['views']:
    path=Path(v['path'])
    assert hashlib.sha256(path.read_bytes()).hexdigest()==v['sha256']
    col=list(labels).index(v['finish']);row=('gold','silver').index(v['trim'])
    x,y=col*600,row*680
    draw.text((x+18,y+18),f'{labels[v["finish"]]} / {v["trim"]}',font=font,fill='white')
    im=Image.open(path).convert('RGBA')
    board.paste(im,(x,y+70),im)
dest=out/'all_shield_finishes_gold_silver.jpg';board.save(dest,quality=96)
(H/'board_receipt.json').write_text(json.dumps({'path':str(dest),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'size':list(board.size),'native_renders':10,'processing':'RGBA compositing onto review background, labels only; no resampling, repaint, recolouring or sharpening'},indent=2)+'\n')
print(dest)
