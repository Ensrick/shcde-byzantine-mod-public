"""Label real R49 coat renders; no repainting, texture generation or pose edits."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE.parent/'review/six_coats_r49';WORK=HERE/'_work'
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',25)
BG=(45,48,52,255);SIZE=640
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def panel(coat,facing):
    p=OUT/'frames'/f'{coat}_f{facing}.png';assert sha(p)==manifest['rendered_files_sha256'][p.name]
    with Image.open(p) as im:
        assert im.size==(SIZE,SIZE);box=im.getchannel('A').getbbox();assert box and min(box)>0 and max(box)<SIZE
        canvas=Image.new('RGBA',(SIZE,SIZE+46),BG);canvas.alpha_composite(im,(0,46))
    ImageDraw.Draw(canvas).text((16,10),coat,font=FONT,fill='white')
    return canvas.convert('RGB')
manifest=json.loads((WORK/'manifest.json').read_text(encoding='utf-8'))
for coat in ('Palomino','White'):
    saved=json.loads((WORK/(coat+'_saved_checks.json')).read_text(encoding='utf-8'))
    entry=next(c for c in manifest['coats'] if c['coat']==coat)
    assert saved['candidate_sha256']==entry['candidate_sha256']==sha(Path(entry['candidate_scene']))
sheet=Image.new('RGB',(SIZE*3,(SIZE+46)*2),BG[:3])
for i,coat in enumerate(manifest['coats_order']):sheet.paste(panel(coat,2),((i%3)*SIZE,(i//3)*(SIZE+46)))
sheet.save(OUT/'all_six_coats.jpg',quality=95)
sheet=Image.new('RGB',(SIZE*3,(SIZE+46)*2),BG[:3])
for i,coat in enumerate(manifest['coats_order']):sheet.paste(panel(coat,5),((i%3)*SIZE,(i//3)*(SIZE+46)))
sheet.save(OUT/'all_six_coats_left.jpg',quality=95)
sheet=Image.new('RGB',(SIZE*2,(SIZE+46)*2),BG[:3])
for col,coat in enumerate(('Palomino','White')):
    for row,facing in enumerate((2,5)):sheet.paste(panel(coat,facing),(col*SIZE,row*(SIZE+46)))
sheet.save(OUT/'palomino_white.jpg',quality=95)
sheet=Image.new('RGB',(SIZE*2,SIZE+46),BG[:3])
for col,coat in enumerate(('Palomino','White')):sheet.paste(panel(coat,0),(col*SIZE,0))
sheet.save(OUT/'palomino_white_rear.jpg',quality=95)
for coat in ('Palomino','White'):panel(coat,2).save(OUT/(coat.lower()+'_front_quarter.png'))
report={'source_manifest_sha256':sha(WORK/'manifest.json'),'operation':'Background/captions and side-by-side layout on actual Cycles PNGs; complete original canvas retained.',
    'output_sha256':{p.name:sha(p) for p in OUT.glob('*') if p.is_file()},'author_review':'pending','installed':False}
(WORK/'media_receipt.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(OUT/'palomino_white.jpg')
