"""Package full-resolution, unedited close-ups on the review background."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/torso_closeups_r1'
manifest=json.loads((OUT/'manifest.json').read_text())
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',26)
receipt={}
for view in manifest['views']:
 path=OUT/'frames'/f"{view['name']}.png"
 with Image.open(path) as raw:
  raw=raw.convert('RGBA');assert raw.size==(1200,1200)
  assert raw.getchannel('A').getbbox(),path
  base=Image.new('RGBA',raw.size,(43,45,49,255));base.alpha_composite(raw)
  jpg=Image.new('RGB',(1200,1250),(43,45,49));jpg.paste(base.convert('RGB'),(0,50))
  ImageDraw.Draw(jpg).text((20,10),view['label'],font=font,fill='white')
  dest=OUT/f"{view['name']}.jpg";jpg.save(dest,quality=96,subsampling=0)
  receipt[dest.name]={'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'bytes':dest.stat().st_size,
                      'render_pixels':[1200,1200],'resized':False,'retouched':False}
(OUT/'review_receipt.json').write_text(json.dumps({'outputs':receipt,'author_review':'pending','installed':False,
 'composer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},indent=2))
print(json.dumps(receipt,indent=2))
