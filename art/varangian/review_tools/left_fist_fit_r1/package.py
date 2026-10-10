"""Native rendered before/after comparisons, labelled and hash-bound."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/left_fist_fit_r1'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
report=json.loads((O/'manifest.json').read_text(encoding='utf-8'));renders=json.loads((O/'render_receipt.json').read_text(encoding='utf-8'));assert len(renders)==6
for entry in renders:assert sha(O/entry['file'])==entry['sha256']
try:font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
except OSError:font=ImageFont.load_default()
records=[]
for view in ['front_oblique','back_oblique','side']:
 sheet=Image.new('RGB',(1536,776),(78,82,84));draw=ImageDraw.Draw(sheet)
 for i,case in enumerate(['baseline','candidate']):
  src=Image.open(O/case/(view+'.png')).convert('RGBA');assert src.size==(768,720);sheet.paste(src,(i*768,56),src);draw.text((i*768+18,17),'Before: missing glove surface' if case=='baseline' else 'Candidate: original glove surface restored',font=font,fill=(245,245,245))
 p=O/(view+'_comparison.jpg');sheet.save(p,quality=96,subsampling=0);records.append({'file':p.name,'sha256':sha(p),'view':view,'size':sheet.size})
(H/'MEDIA_RECEIPT.json').write_text(json.dumps({'candidate_sha256':report['candidate_sha256'],'source_sha256':report['source_sha256'],'render_receipt_sha256':sha(O/'render_receipt.json'),'comparisons':records,'processing':'Original native PNG alpha composed over charcoal, labels added, no pose/pixel warping or simulation filtering.'},indent=2),encoding='utf-8');print('FIST_COMPARISONS_PACKAGED')
