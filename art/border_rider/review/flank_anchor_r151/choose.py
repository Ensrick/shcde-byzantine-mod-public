import json,math
from pathlib import Path
import numpy as np
O=Path(__file__).resolve().parent
x=json.loads((O/'flank_search.json').read_bytes());records=[]
for row in x['records']:
    layers=row['layers'];assert all(l['valid'] for l in layers),[(l['frame'],len(l['valid'])) for l in layers if not l['valid']]
    solutions=[]
    for start,s in enumerate(layers[0]['valid']):
        costs=[];parents=[]
        c=np.full(len(layers[0]['valid']),np.inf);c[start]=s['cost'];costs.append(c);parents.append(None)
        for i in range(1,len(layers)):
            a=np.array([v['axis'] for v in layers[i-1]['valid']]);b=np.array([v['axis'] for v in layers[i]['valid']]);angles=np.degrees(np.arccos(np.clip(b@a.T,-1,1)));score=angles**2*4+costs[-1][None,:];score[angles>9]=np.inf;p=np.argmin(score,axis=1);costs.append(np.array([v['cost'] for v in layers[i]['valid']])+score[np.arange(len(b)),p]);parents.append(p)
        for j,e in enumerate(layers[-1]['valid']):
            if e['tilt']!=s['tilt'] or e['az']!=s['az'] or not np.isfinite(costs[-1][j]):continue
            total=float(costs[-1][j]);path=[]
            for i in reversed(range(len(layers))):path.append({**layers[i]['valid'][j],'frame':layers[i]['frame']});j=int(parents[i][j]) if i else 0
            solutions.append((total,list(reversed(path))))
    assert solutions,'No periodic bounded flank path'
    path=min(solutions,key=lambda a:a[0])[1];record={k:v for k,v in row.items() if k not in ('layers','poses')};record['path']=path;records.append(record)
    print(row['id'],[(p['frame'],p['tilt'],p['az'],round(p['surface_distance'],3)) for p in path])
(O/'chosen.json').write_text(json.dumps({'records':records},indent=2)+'\n',encoding='utf-8')
