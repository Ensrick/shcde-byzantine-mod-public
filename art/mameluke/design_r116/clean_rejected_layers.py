"""Keep compact failed comparisons, remove superseded full-frame derivatives."""
from pathlib import Path
import json,subprocess
import media
H=Path(__file__).parent;root=Path('C:/CodexArtReviews/shcde-mameluke-r116').resolve();removed=[]
for style in ['scale','lamellar']:
 final=json.loads((H/(style+'_layer_anatomy_delivery.json')).read_text());assert final['all_numeric_pass'] and final['anatomical_layer_labels']
 for row in final['deliverables']:assert media.sha(row['path'])==row['sha256']
 for suffix in ['_layer_delivery.json','_layer_corrected_delivery.json']:
  old=json.loads((H/(style+suffix)).read_text())
  for row in old['deliverables']:
   p=Path(row['path']).resolve();assert p.is_relative_to(root) and p.suffix=='.webp'
   if 'layer_comparison' in p.name:continue
   assert media.sha(p)==row['sha256'];removed.append({'path':str(p),'sha256':row['sha256'],'reason':'Superseded owned proof frames; final anatomy full/upper/lower/composite verified, two compact failed comparison sheets retained per style.'})
(H/'rejected_layer_cleanup.json').write_text(json.dumps({'files':removed,'source_scenes_untouched':True},indent=2)+'\n')
for row in removed:Path(row['path']).unlink()
print('Removed superseded full-frame proof derivatives:',len(removed))
