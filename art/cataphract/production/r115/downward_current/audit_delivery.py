"""Hash original sources and check the actual full-horse render boundary."""
from pathlib import Path
import hashlib,json,sys
from PIL import Image
import numpy as np
H=Path(__file__).resolve().parent
R=H.parents[4]
sys.path.insert(0,str(H.parent))
from cpu_guard import bound_current_process
bound_current_process()
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
pre=read(H/'preflight.json');rec=read(H/'candidate_receipt.json')
sources=[]
for key in ['forward_original','downward_original','approved_forward']:
    row=pre[key]
    actual=sha(R/row['scene'])
    assert actual==row['sha256']
    sources.append({'role':key,'path':row['scene'],'sha256':actual,'unchanged':True})
assert sha(R/rec['scene'])==rec['scene_sha256']
render=read(H/'render_receipt.json')
assert len(render['rows'])==153 and render['scene_sha256']==rec['scene_sha256']
framing=[]
for row in render['rows']:
    path=R/row['path'];assert sha(path)==row['sha256']
    if row['view']!='quarter_full':continue
    im=Image.open(path);assert im.mode=='RGBA'
    a=np.array(im.getchannel('A'))
    y,x=np.where(a>8)
    margin=min(int(x.min()),int(y.min()),a.shape[1]-1-int(x.max()),a.shape[0]-1-int(y.max()))
    framing.append({'frame':row['frame'],'minimum_alpha_margin_px':margin})
checks=read(H/'checks.json');assert checks['status'].startswith('PASS')
out={'scene_sha256':rec['scene_sha256'],'original_sources':sources,
     'full_horse_views':51,'minimum_full_horse_border_margin_px':min(x['minimum_alpha_margin_px'] for x in framing),
     'framing':framing,'all153_raw_image_hashes_verified':True,
     'source_duration_seconds':render['duration_seconds'],
     'status':'MEASURED source integrity and full-horse framing; boundary gate follows'}
(H/'delivery_audit.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
assert len(framing)==51 and min(x['minimum_alpha_margin_px'] for x in framing)>0,framing
out['status']='PASS source integrity and full-horse framing; author review separate'
(H/'delivery_audit.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
print(out['status'],out['minimum_full_horse_border_margin_px'])
