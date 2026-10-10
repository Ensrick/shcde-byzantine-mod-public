"""Compare actual paired cached/uncached native phase pixels."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT=Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-sword-inspection-r12-20261009')
results=[]
for stage in ('neutral','mask'):
    for state in ('clothed','bare'):
        paths=[ROOT/'gpu_probe_d'/f'{stage}_{state}_right_000.png',
               ROOT/'cache_probe_d'/f'{stage}_{state}_right_001.png']
        pixels=[np.array(Image.open(p).convert('RGBA')).astype(float) for p in paths]
        assert np.array_equal(pixels[0][:,:,3],pixels[1][:,:,3]),'Cached alpha drift'
        delta=np.abs(pixels[0][:,:,:3]-pixels[1][:,:,:3])
        result=dict(stage=stage,state=state,mean_difference=float(delta.mean()),maximum_difference=float(delta.max()))
        assert result['mean_difference']<.5 and result['maximum_difference']<20,result
        results.append(result)
(ROOT/'cache_comparison.json').write_text(json.dumps(dict(results=results,
    limits='Same actual frame181, camera, OptiX32 settings and source; this single-phase probe is not full cached-action certification.'),indent=2)+'\n')
print(json.dumps(results))
