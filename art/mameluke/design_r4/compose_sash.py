from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import hashlib,json
HERE=Path(__file__).resolve().parent;OUT=HERE/'review'
m=json.loads((HERE/'sash_manifest.json').read_text());r=json.loads((OUT/'sash_media_receipt.json').read_text())
assert r['candidate_sha256']==m['candidate_sha256']
for row in r['views']:assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
for view in ('front','side','rear','quarter'):
    sheet=Image.new('RGB',(1400,760),(38,41,47));d=ImageDraw.Draw(sheet)
    for i,state in enumerate(('before','after')):
        im=Image.open(OUT/f'sash_{state}_{view}.png').convert('RGBA')
        sheet.paste(im,(i*700,55),im)
        d.text((i*700+18,16),f'{state.capitalize()} / {view}',font=font,fill='white')
    sheet.save(OUT/f'sash_comparison_{view}.jpg',quality=93)
print('Matched sash comparisons composed.')
