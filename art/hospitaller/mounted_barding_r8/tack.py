"""Resolve the hash-locked donor's tack islands across duplicated UV seams."""
from collections import defaultdict
import numpy as np


def parts(obj):
    points=np.array([list(obj.matrix_world@v.co) for v in obj.data.vertices])
    adj=[set() for _ in points]
    same=defaultdict(list)
    for i,p in enumerate(points):
        same[tuple(round(float(v),5) for v in p)].append(i)
    for ids in same.values():
        for i in ids:
            adj[i].update(ids)
    for edge in obj.data.edges:
        a,b=edge.vertices
        adj[a].add(b)
        adj[b].add(a)
    seen=set()
    result=[]
    for i in range(len(points)):
        if i in seen:
            continue
        stack=[i]
        seen.add(i)
        ids=[]
        while stack:
            j=stack.pop()
            ids.append(j)
            for k in adj[j]:
                if k not in seen:
                    seen.add(k)
                    stack.append(k)
        p=points[ids]
        result.append({'id':min(ids),'vertices':len(ids),'indices':sorted(ids),
                       'minimum':p.min(0).tolist(),'maximum':p.max(0).tolist()})
    return result


def selection(obj,cfg):
    found={p['id']:p for p in parts(obj)}
    chosen=[]
    for expected in cfg['remove_parts']:
        p=found[expected['id']]
        assert p['vertices']==expected['vertices']
        assert p['minimum'][1]>.14 and p['minimum'][2]>1.09
        chosen.append(dict(p,role=expected['role']))
    indices={i for p in chosen for i in p['indices']}
    assert len(chosen)==11 and len(indices)==978
    return indices,chosen
