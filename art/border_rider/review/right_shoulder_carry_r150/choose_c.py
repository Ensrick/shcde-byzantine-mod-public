"""Periodic bounded path through actual full-action auditions."""
import json,numpy as np
from pathlib import Path
O=Path(__file__).resolve().parent
data=json.loads((O/'motion_search_c.json').read_bytes());chosen=[]
for row in data['records']:
    alternatives=[]
    for case in row['contacts']:
        poses=case['poses']
        if len(poses)!=25 or not all(p['valid'] for p in poses):continue
        arrays=[np.array([v['local_axis'] for v in p['valid']]) for p in poses]
        below=[np.array([v['below'] for v in p['valid']]) for p in poses]
        edges=[]
        for j in range(1,25):
            angle=np.degrees(np.arccos(np.clip(arrays[j-1]@arrays[j].T,-1,1)))
            cost=angle**2+200*(below[j-1][:,None]-below[j][None,:])**2
            cost[angle>25]=np.inf;edges.append(cost)
        best=None
        for start,initial in enumerate(poses[0]['valid']):
            score=np.full(len(arrays[0]),np.inf);score[start]=initial['tilt']**2*2;back=[]
            for j in range(1,25):
                scores=score[:,None]+edges[j-1];indexes=np.argmin(scores,axis=0);score=scores[indexes,np.arange(len(arrays[j]))]+np.array([v['tilt']**2*.006 for v in poses[j]['valid']]);back.append(indexes)
            endpoint=np.linalg.norm(arrays[-1]-arrays[0][start],axis=1)<1e-7
            endpoint &= abs(below[-1]-below[0][start])<1e-7
            score[~endpoint]=np.inf;end=int(np.argmin(score))
            if np.isfinite(score[end]) and (best is None or score[end]<best[0]):
                path=[end]
                for indexes in back[::-1]:path.append(int(indexes[path[-1]]))
                path.reverse();best=(float(score[end]),[{**p['valid'][i],'frame':p['frame']} for p,i in zip(poses,path)])
        if best:alternatives.append((best[0],case['contact'],best[1]))
    if alternatives:
        score,contact,path=min(alternatives,key=lambda p:p[0]);chosen.append({'id':row['id'],'source':row['source'],'source_sha256':row['source_sha256'],'contact':contact,'path':path,'coarse_pass':True,'cost':score})
        print(row['id'],'right contact',contact['indices'],'start tilt',path[0]['tilt'],'max tilt',max(p['tilt'] for p in path),'cost',round(score,1))
    else:print(row['id'],'NO complete bounded near-upright periodic route')
assert not (O/'chosen_c.json').exists()
(O/'chosen_c.json').write_text(json.dumps({'records':chosen,'installed':False,'author_review':'pending'},indent=2)+'\n',encoding='utf-8')
