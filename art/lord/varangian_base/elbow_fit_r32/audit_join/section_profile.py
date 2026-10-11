"""Source-ID plane sections for original-arm / donor elbow alignment.

Uses actual raw fitted meshes in their common original-arm rest frame. Report
closed-contour centroids where they exist; never substitute vertex averages for
surface centers or assume an open source contour is missing fabric.
"""
import json,sys
from pathlib import Path
import numpy as np

capture=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=False)
m=json.loads((capture/'baseline.json').read_text());assert m['source_sha256']=='6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112'
objects=m['objects'];heads=np.array(m['rest_heads_local'])

def section(q,tri,c,n):
    # Stable orthogonal chart for the unposed rest section.
    a=np.array([0.,0.,1.]);a-=n*(a@n);a/=np.linalg.norm(a);b=np.cross(n,a)
    V=q[tri];d=np.einsum('tvj,j->tv',V-c,n);eligible=np.where((d.min(1)<-1e-8)&(d.max(1)>1e-8))[0]
    points=[];segments=[];index={}
    for ti in eligible:
        ps=[]
        for j,k in [(0,1),(1,2),(2,0)]:
            if d[ti,j]*d[ti,k]<0:
                t=d[ti,j]/(d[ti,j]-d[ti,k]);p=(1-t)*V[ti,j]+t*V[ti,k];ps.append(p)
        if len(ps)!=2:continue
        ids=[]
        for p in ps:
            key=tuple(np.rint(p/1e-6).astype(int))
            if key not in index:index[key]=len(points);points.append(p)
            ids.append(index[key])
        if ids[0]!=ids[1]:segments.append(tuple(sorted(ids)))
    points=np.array(points);segments=sorted(set(segments));neighbors={i:[] for i in range(len(points))}
    for i,j in segments:neighbors[i].append(j);neighbors[j].append(i)
    components=[];remaining=set(neighbors)
    while remaining:
        todo=[min(remaining)];ids=[]
        while todo:
            i=todo.pop()
            if i not in remaining:continue
            remaining.remove(i);ids.append(i);todo.extend(neighbors[i])
        closed=all(len(neighbors[i])==2 for i in ids)
        row={'points':len(ids),'closed_contour':closed,'degrees':sorted(set(len(neighbors[i]) for i in ids))}
        if closed:
            ordered=[ids[0]];last=-1;current=ids[0]
            while True:
                nxt=next(i for i in neighbors[current] if i!=last)
                if nxt==ordered[0]:break
                ordered.append(nxt);last,current=current,nxt
            P=points[ordered]-c;xy=np.column_stack([P@a,P@b]);N=np.roll(xy,-1,axis=0)
            cross=xy[:,0]*N[:,1]-N[:,0]*xy[:,1];area=cross.sum()/2
            center=((xy+N)*cross[:,None]).sum(0)/(6*area)
            world=c+a*center[0]+b*center[1]
            row.update({'signed_area_m2':float(area),'area_m2':float(abs(area)),
                'centroid':world.tolist(),'centroid_offset_from_chain_m':(world-c).tolist(),
                'centroid_radial_offset_m':float(np.linalg.norm(world-c)),
                'section_bounds':[(points[ids].min(0)).tolist(),(points[ids].max(0)).tolist()]})
        components.append(row)
    return {'raw_intersecting_triangles':len(eligible),'segments':len(segments),'contours':components}

records=[]
for si,side in enumerate(['l','r']):
    E=heads[si,1];W=heads[si,2];axis=(W-E)/np.linalg.norm(W-E)
    for offset in [-.025,0.,.025,.05]:
        c=E+axis*offset;profiles={}
        for name in ['Lord_R26_Original_Quaternius_Arms',f'Lord_R30_Scale_upper_{side}',f'Lord_R30_Scale_lower_{side}']:
            obj=objects[name];q=np.array(obj['state']['co']);tri=np.array(obj['triangles'])
            # Side-specific spatial restriction avoids another arm section.
            sign=1 if side=='l' else -1;tri=tri[np.mean(q[tri,0],axis=1)*sign>0]
            profiles[name]=section(q,tri,c,axis)
        joined_q=[];joined_tri=[];start=0
        for name in [f'Lord_R30_Scale_upper_{side}',f'Lord_R30_Scale_lower_{side}']:
            o=objects[name];q=np.array(o['state']['co']);tri=np.array(o['triangles'])
            joined_q.append(q);joined_tri.append(tri+start);start+=len(q)
        profiles['upper_lower_common_rest_union']=section(np.vstack(joined_q),np.vstack(joined_tri),c,axis)
        records.append({'side':side,'offset_m':offset,'center':c.tolist(),'axis':axis.tolist(),'profiles':profiles})
report={'status':'SOURCE REST-FRAME PLANE SECTION DIAGNOSIS; NOT CANDIDATE FIT','source_sha256':m['source_sha256'],
    'capture':str(capture),'records':records,
    'limits':'Raw geometry is in the original-arm common rest frame. Closed surface-section centroids are area-derived; source sleeve is clothing, not naked skin, and its radius is not a universal human limit. Section is not a motion or visible coverage check. Open contours are explicitly recorded rather than asserted closed.'}
(out/'sections.json').write_text(json.dumps(report,indent=2))
for row in records:
    if row['offset_m']==0:print('## raw elbow plane section',row,flush=True)
