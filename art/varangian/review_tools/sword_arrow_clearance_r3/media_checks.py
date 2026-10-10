"""Verify complete native render banks and frame bounds; no visual verdict."""
import json
from PIL import Image
from common import *
r=json.loads((OUT/'manifest.json').read_text())
assert sha(OUT/r['candidate'])==r['candidate_sha256']
receipt=json.loads((OUT/'media_receipt.json').read_text())
result={}
for view,rec in receipt.items():
 assert rec['candidate_sha256']==r['candidate_sha256']
 assert list(rec['frames'])==[f'{f:03}.png' for f in range(163)]
 bounds=[]
 for filename,digest in rec['frames'].items():
  p=OUT/'frames'/view/filename
  assert sha(p)==digest
  im=Image.open(p).convert('RGBA');assert im.size==(400,400)
  bbox=im.getchannel('A').getbbox();assert bbox
  pad=min(bbox[0],bbox[1],400-bbox[2],400-bbox[3])
  assert pad>0,('Cropped native frame',view,filename,bbox)
  bounds.append({'frame':int(p.stem),'bbox':bbox,'minimum_edge_padding':pad})
 for bank in rec['banks']:assert sha(OUT/bank['path'])==bank['sha256']
 result[view]={'native_frames':163,'minimum_edge_padding':min(x['minimum_edge_padding'] for x in bounds),'bounds':bounds}
record('media_checks.json',{'candidate_sha256':r['candidate_sha256'],'views':result,'scope':'Actual alpha bounds and hash-pinned complete native samples; not cloth quality or author approval'})
print('MEDIA_CHECKS', {k:v['minimum_edge_padding'] for k,v in result.items()})
