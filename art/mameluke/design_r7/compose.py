from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
HERE=Path(__file__).resolve().parent;OUT=HERE/'review'
m=json.loads((HERE/'manifest.json').read_text());r=json.loads((OUT/'media_receipt.json').read_text());assert r['candidate_sha256']==m['candidate_sha256']
for row in r['views']:assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
for view in ('front','side'):
    sheet=Image.new('RGB',(1300,755),(38,41,47));d=ImageDraw.Draw(sheet)
    for i,state in enumerate(('before','after')):
        im=Image.open(OUT/f'helmet_{state}_{view}.png').convert('RGBA');sheet.paste(im,(650*i,55),im)
        d.text((650*i+18,16),f'{state.capitalize()} / {view}',fill='white',font=font)
    sheet.save(OUT/f'helmet_comparison_{view}.jpg',quality=93)
sheet=Image.new('RGB',(1300,755),(38,41,47));d=ImageDraw.Draw(sheet)
for i,view in enumerate(('rear','quarter')):
    im=Image.open(OUT/f'helmet_after_{view}.png').convert('RGBA');sheet.paste(im,(650*i,55),im);d.text((650*i+18,16),f'Updated / {view}',fill='white',font=font)
sheet.save(OUT/'helmet_other_views.jpg',quality=93)
print('Helmet comparisons composed.')
