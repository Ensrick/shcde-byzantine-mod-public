"""Three decoded transport samples vs original montage bytes; no image edits."""
from pathlib import Path
from PIL import Image
import json,sys,numpy as np
out=Path(sys.argv[-1]);receipt=json.loads((out/'decode.json').read_text());src=Path(receipt['source_directory']);rows=[]
for sample in receipt['samples']:
 ordinal=sample['video_frame'];a=np.array(Image.open(sample['image']).convert('RGB'),dtype=float)
 b=np.array(Image.open(src/f'frame_{ordinal:03d}.png').convert('RGB'),dtype=float);assert a.shape==b.shape
 error=float(np.abs(a-b).mean());rows.append(dict(video_frame=ordinal,mean_absolute_rgb_error_255=error));assert error<6,(ordinal,error)
result=dict(movie=receipt['movie'],samples=rows,threshold_mean_absolute_rgb_255=6,pass_transport=True,scope='Decoded first/middle/final frames vs untouched montage images; transport only, not motion approval')
(out/'pixel_audit.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
