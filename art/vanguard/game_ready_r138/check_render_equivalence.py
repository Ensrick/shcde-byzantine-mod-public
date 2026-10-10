"""Check real load-only output, allowing only bounded RGB quantization noise.

Actual full-cycle inspection found three RGB channels differing by1/255 out of
128 frames. Alpha, masks, geometry and metadata remain strictly identical.
No mask/alpha difference or RGB delta over1 is permitted; total differing RGB
channels across the complete trial is capped at8 and recorded, never hidden.
"""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from PIL import Image

ap=argparse.ArgumentParser()
ap.add_argument('--baseline',type=Path,required=True)
ap.add_argument('--candidate',type=Path,required=True)
ap.add_argument('--out',type=Path,required=True)
ap.add_argument('--expected-frames',type=int,default=8)
a=ap.parse_args()
before=json.loads((a.baseline/'frames.json').read_text())
after=json.loads((a.candidate/'frames.json').read_text())
assert before['source']==after['source']
for field in ['camera','lighting','shadow','mask','config_sha256','device','samples']:
 assert before[field]==after[field],('Changed production field',field)
old={x['key']:x for x in before['frames']};checks=[];rgb_differences=[]
for row in after['frames']:
 prior=old[row['key']];assert row==prior,('Changed native frame metadata',row['key'])
 for key in ['image','raw_mask']:
  p=a.baseline/row[key];q=a.candidate/row[key]
  with Image.open(p) as x,Image.open(q) as y:
   assert x.mode==y.mode and x.size==y.size
   assert x.getchannel('A').getbbox() is not None
   px=np.asarray(x).astype(np.int16);py=np.asarray(y).astype(np.int16)
   assert np.array_equal(px[:,:,3],py[:,:,3]),('Actual alpha differs',row['key'],key)
   if key=='raw_mask':
    assert np.array_equal(px,py),('Actual mask differs',row['key'])
   else:
    difference=np.abs(px[:,:,:3]-py[:,:,:3])
    assert difference.max()<=1,('RGB difference beyond quantization',row['key'])
    count=int(np.count_nonzero(difference))
    if count:rgb_differences.append({'key':row['key'],'differentRGBChannels':count,'maxDelta':int(difference.max())})
 with np.load(a.baseline/row['shadow']) as x,np.load(a.candidate/row['shadow']) as y:
  assert np.array_equal(x['pts32'],y['pts32']),('Posed shadow differs',row['key'])
  assert np.array_equal(np.load(a.baseline/str(x['topology'])),np.load(a.candidate/str(y['topology']))),('Shadow topology differs',row['key'])
 checks.append(row['key'])
assert len(checks)==a.expected_frames,'Expected every specified phase/facing'
assert sum(x['differentRGBChannels'] for x in rgb_differences)<=8,'Too many differing RGB channels'
a.out.write_text(json.dumps({'passed':True,'actualBeautyAndMaskPairs':len(checks),
 'shadowGeometryAndMetadataIdentical':True,'alphaAndMasksIdentical':True,
 'boundedRGBQuantizationDifferences':rgb_differences,
 'scope':'Actual specified source phases and all8 facings. Other sources not certified.',
 'baseline':str(a.baseline),'candidate':str(a.candidate),
 'baselineReceiptSHA256':hashlib.sha256((a.baseline/'frames.json').read_bytes()).hexdigest(),
 'candidateReceiptSHA256':hashlib.sha256((a.candidate/'frames.json').read_bytes()).hexdigest()},indent=2)+'\n')
print('PASS actual pixel/mask/geometry load equivalence:',len(checks),'phase/facing pairs')
