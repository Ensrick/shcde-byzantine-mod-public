from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import hashlib,json
HERE=Path(__file__).resolve().parent;OUT=HERE/'review';m=json.loads((HERE/'manifest.json').read_text());r=json.loads((OUT/'media_receipt.json').read_text())
assert r['candidate_sha256']==m['candidate_sha256']
for row in r['views']:assert hashlib.sha256((HERE.parents[2]/row['path']).read_bytes()).hexdigest()==row['sha256']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23)
sheet=Image.new('RGB',(1500,710),(38,41,47));d=ImageDraw.Draw(sheet)
for i,(name,title) in enumerate([('original_cataphract_material','Original Cataphract lamellar'),('dark_glossy_leather_front','Same armor / dark polished leather')]):
 im=Image.open(OUT/f'{name}.png').convert('RGBA').crop((0,120,750,700))
 sheet.paste(im,(i*750,65),im);d.text((i*750+15,15),title,font=font,fill='white')
d.text((15,675),'Same geometry, plate textures, pose, camera and production lights. Material review pending.',font=font,fill=(205,210,218))
sheet.save(OUT/'original_armor_dark_leather.jpg',quality=94)
sheet=Image.new('RGB',(1500,710),(38,41,47));d=ImageDraw.Draw(sheet)
for i,(name,title) in enumerate([('dark_glossy_leather_quarter','Dark leather / three-quarter'),('dark_glossy_leather_rear','Dark leather / rear')]):
 im=Image.open(OUT/f'{name}.png').convert('RGBA').crop((0,120,750,700))
 sheet.paste(im,(i*750,65),im);d.text((i*750+15,15),title,font=font,fill='white')
d.text((15,675),'Static material correction; helmet/shield replacements remain unresolved.',font=font,fill=(205,210,218))
sheet.save(OUT/'dark_leather_other_views.jpg',quality=94)
print('R3 material comparison composed.')
