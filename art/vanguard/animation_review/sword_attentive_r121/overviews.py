"""Assemble every existing QA phase into bounded inspection pages."""
import json,sys
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;m=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'));root=Path(m['raw_render_root'])/'review'
for view in sys.argv[1:] or ('front_quarter','sword_side','rear_quarter'):
 for band,(start,end) in enumerate(((1,4),(4,7),(7,11)),1):
  sheets=[Image.open(root/f'qa_{view}_{i}.jpg').convert('RGB') for i in range(start,end)]
  out=Image.new('RGB',(1024,542*len(sheets)),(35,35,35))
  for j,im in enumerate(sheets):out.paste(im,(0,542*j))
  out.save(root/f'all_phases_{view}_{band}.jpg',quality=96)
 print(view,'all 78 phases assembled for inspection',flush=True)
