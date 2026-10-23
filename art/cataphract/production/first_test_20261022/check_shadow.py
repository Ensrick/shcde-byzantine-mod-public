from pathlib import Path
import sys,time,json
import numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path[:0]=[str(H),str(R/'art/hoplite/sprites')]
import finish_sprites as fs
from fast_shadow import shadow_coverage
rng=np.random.default_rng(19);reports=[]
for count in [1,10,100,30000]:
    pts=rng.uniform(2,382,(count*3,2));tri=np.arange(count*3).reshape(-1,3)
    t=time.monotonic();a=fs.shadow_coverage(pts,tri,(384,384),4);old=time.monotonic()-t;t=time.monotonic();b=shadow_coverage(pts,tri,(384,384),4);new=time.monotonic()-t
    error=int(np.max(np.abs(np.asarray(a).astype(int)-np.asarray(b).astype(int))));reports.append({'triangles':count,'max_alpha_error':error,'old_seconds':old,'new_seconds':new});assert error==0,reports[-1]
out=R/'_work/cataphract-first-test-20261022/shadow_check.json';out.write_text(json.dumps({'status':'PASS actual Pillow output equivalence on finite positive-coordinate fixtures','rows':reports,'limits':'Actual native source shapes must also compare before production adoption.'},indent=2)+'\n',encoding='utf8');print(reports)
if len(sys.argv)>1:
    raw=Path(sys.argv[1]);manifest=json.loads((raw/'frames.json').read_text());native=[]
    for f in manifest['frames']:
        data=np.load(raw/f['shadow']);pts=data['pts32']/32.;tri=np.load(raw/str(data['topology']));ss=manifest['shadow']['supersample']
        a=fs.shadow_coverage(pts,tri,(384,384),ss);b=shadow_coverage(pts,tri,(384,384),ss)
        error=int(np.max(np.abs(np.asarray(a).astype(int)-np.asarray(b).astype(int))));native.append({'key':f['key'],'triangles':len(tri),'max_alpha_error':error});assert error==0,native[-1]
    out.write_text(json.dumps({'status':'PASS finite fixtures and actual eight-facing native projected shadow pixels exact','fixtures':reports,'native':native},indent=2)+'\n',encoding='utf8');print('Actual native faces PASS',len(native))
