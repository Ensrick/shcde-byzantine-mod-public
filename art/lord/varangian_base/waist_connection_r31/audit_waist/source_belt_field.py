"""Deterministic pristine-belt angular/height field; NumPy only, no Blender.

The chart samples ONLY the decoded human-authored belt triangles. At a fixed
periodic angle, source height is clamped to that angle's actual source support.
When inner/outer torus sheets overlap, the outermost geometric sheet is selected
explicitly. This inferred exterior selection is distinct from source skin data.
Interpolate full named skin first, then restrict/normalize the three waist owners.
"""
import hashlib, json
from pathlib import Path
import numpy as np

OWN = Path(__file__).parent
OWNERS = ('pelvis','spine_01','spine_02')
SOURCE_JSON_SHA = 'b8a1765056917fe079789bbe6bc379f3a8d2a2bc6ea1d312805bfcdfeab464b0'
CURRENT_HEADS = {
    'pelvis': [0.,.042999982833862305,.854189932346344],
    'spine_01': [2.330280811520778e-16,.006900038570165634,.9648000001907349],
    'spine_02': [2.47571713130057e-10,-.0038999486714601517,1.0600199699401855],
}

def _height(z, heads):
    a,b,c=[heads[n][2] for n in OWNERS]
    return (z-a)/(b-a) if z<=b else 1+(z-b)/(c-b)

def _z_from_height(h, heads):
    a,b,c=[heads[n][2] for n in OWNERS]
    return a+h*(b-a) if h<=1 else b+(h-1)*(c-b)

def _center(z, heads):
    k=0 if z<=heads['spine_01'][2] else 1
    a,b=[np.array(heads[n]) for n in OWNERS[k:k+2]]
    t=(z-a[2])/(b[2]-a[2])
    return (1-t)*a+t*b

class BeltSpatialGuide:
    def __init__(self, source=None, current_heads=None):
        self.path=Path(source) if source else OWN/'pristine_belt/pristine_belt_source.json'
        self.sha=hashlib.sha256(self.path.read_bytes()).hexdigest()
        assert self.sha==SOURCE_JSON_SHA, ('Unpinned pristine belt source',self.sha)
        self.source=json.loads(self.path.read_text())
        self.current_heads=current_heads or CURRENT_HEADS
        self.heads={n:self.source['bind_landmarks'][n]['blender_head'] for n in OWNERS}
        self.points=np.array(self.source['positions_blender'])
        self.tri=np.array(self.source['triangles_local'],dtype=int)
        self.global_tri=np.array(self.source['source_global_triangle_ids'],dtype=int)
        self.full_owners=sorted({n for row in self.source['named_weights_full'] for n in row})
        self.full=np.array([[row.get(n,0.) for n in self.full_owners] for row in self.source['named_weights_full']])
        self.central_ids=[self.full_owners.index(n) for n in OWNERS]
        angles=np.array([np.arctan2(p[1]-_center(p[2],self.heads)[1],p[0]-_center(p[2],self.heads)[0]) for p in self.points])
        theta=angles[self.tri]
        self.theta=theta[:,0,None]+(theta-theta[:,0,None]+np.pi)%(2*np.pi)-np.pi
        self.z=self.points[self.tri,2]
        assert np.max(np.ptp(self.theta,axis=1))<np.pi, 'Unresolved source chart triangle'

    def sample_theta_height(self, theta, anatomical_height):
        theta=(float(theta)+np.pi)%(2*np.pi)-np.pi
        query_z=_z_from_height(float(anatomical_height),self.heads)
        # Unwrap the query to each source triangle's nearby periodic copy.
        q=theta+2*np.pi*np.round((self.theta.mean(axis=1)-theta)/(2*np.pi))
        heights=[]; barys=[]; valid=[]
        for j,k in [(0,1),(1,2),(2,0)]:
            a,b=self.theta[:,j],self.theta[:,k]; span=b-a
            nonvertical=np.abs(span)>1e-12
            t=np.divide(q-a,span,out=np.zeros_like(span),where=nonvertical)
            ok=nonvertical&(t>=-1e-10)&(t<=1+1e-10)
            tc=np.clip(t,0,1)
            bc=np.zeros((len(self.tri),3));bc[:,j]=1-tc;bc[:,k]=tc
            heights.append((1-tc)*self.z[:,j]+tc*self.z[:,k]);barys.append(bc);valid.append(ok)
            # A rare vertical chart edge contributes both endpoints.
            at_edge=(~nonvertical)&(np.abs(q-a)<=1e-10)
            for vertex in [j,k]:
                bc=np.zeros((len(self.tri),3));bc[:,vertex]=1
                heights.append(self.z[:,vertex]);barys.append(bc);valid.append(at_edge)
        h=np.stack(heights,axis=1);bc=np.stack(barys,axis=1);ok=np.stack(valid,axis=1)
        usable=ok.sum(axis=1)>=2
        assert np.any(usable), ('No source angular support',theta)
        lo_id=np.argmin(np.where(ok,h,np.inf),axis=1)
        hi_id=np.argmax(np.where(ok,h,-np.inf),axis=1)
        ii=np.arange(len(self.tri));lo=h[ii,lo_id];hi=h[ii,hi_id]
        sampled=np.clip(query_z,lo,hi)
        t=np.divide(sampled-lo,hi-lo,out=np.zeros(len(lo)),where=np.abs(hi-lo)>1e-12)
        bary=(1-t[:,None])*bc[ii,lo_id]+t[:,None]*bc[ii,hi_id]
        distance=np.abs(sampled-query_z);distance[~usable]=np.inf
        nearest=np.where(distance<=distance.min()+1e-10)[0]
        positions=np.einsum('vk,vkj->vj',bary,self.points[self.tri])
        centers=np.array([_center(z,self.heads) for z in sampled])
        radius=np.linalg.norm(positions[:,:2]-centers[:,:2],axis=1)
        # Exterior source sheet; resolve identical shared-edge faces by stable
        # original triangle ID, never by a whole-body nearest transfer.
        outer=nearest[radius[nearest]>=radius[nearest].max()-1e-8]
        choice=int(outer[np.argmin(self.global_tri[outer])])
        full=bary[choice]@self.full[self.tri[choice]]
        central=full[self.central_ids];mass=float(central.sum())
        assert mass>.9 and np.all(central>=-1e-9)
        weights={n:float(w/mass) for n,w in zip(OWNERS,central)}
        assert abs(sum(weights.values())-1)<1e-12
        trace=dict(source_triangle=int(self.global_tri[choice]),local_triangle=int(choice),
            barycentric=bary[choice].tolist(),theta_radians=theta,anatomical_height_query=float(anatomical_height),
            source_height_query=query_z,source_height_sampled=float(sampled[choice]),
            source_height_clamp_m=float(distance[choice]),extrapolated=bool(distance[choice]>1e-8),
            local_source_support=[float(lo[usable].min()),float(hi[usable].max())],
            outer_sheet_radius_m=float(radius[choice]),outer_tie_triangles=self.global_tri[outer].tolist(),
            full_named_skin={n:float(v) for n,v in zip(self.full_owners,full)},central_mass_before_normalization=mass)
        return weights,trace

    def sample(self, point):
        p=np.array(point,dtype=float);center=_center(p[2],self.current_heads)
        theta=np.arctan2(p[1]-center[1],p[0]-center[0])
        return self.sample_theta_height(theta,_height(p[2],self.current_heads))

    def weights(self, point):
        return self.sample(point)[0]

    def sample_many(self, points):
        samples=[self.sample(p) for p in points]
        return [s[0] for s in samples],[s[1] for s in samples]

if __name__=='__main__':
    import sys
    guide=BeltSpatialGuide()
    out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
    capture=Path('C:/CodexArtBackups/lord-varangian/waist_connection_r31/audit_waist/native_capture_v1')
    data=np.load(capture/'native_motion.npz');report=dict(source_json_sha256=guide.sha,meshes={})
    for i,name in enumerate(['belt','padding','torso','skirt']):
        rows,traces=guide.sample_many(data['raw_'+str(i)])
        values=np.array([[w[n] for n in OWNERS] for w in rows])
        report['meshes'][name]=dict(owners=list(OWNERS),samples=rows,traces=traces,
            owner_range={n:[float(values[:,j].min()),float(values[:,j].max())] for j,n in enumerate(OWNERS)},
            clamped_queries=sum(t['extrapolated'] for t in traces))
        assert np.ptp(values,axis=0).max()>.01, ('Spatial source guide collapsed',name)
    for h in [.8,1.,1.3]:
        left=guide.sample_theta_height(-np.pi+1e-8,h)[0];right=guide.sample_theta_height(np.pi-1e-8,h)[0]
        assert max(abs(left[n]-right[n]) for n in OWNERS)<1e-5, 'Periodic seam mismatch'
    report['status']='PASS spatial variation and periodic chart; source support clamps explicit; no model saves or visual fit certification'
    (out/'spatial_guide_samples.json').write_text(json.dumps(report,indent=2))
    print('## pristine belt spatial guide PASS', {n:{k:v for k,v in r.items() if k in ['owner_range','clamped_queries']} for n,r in report['meshes'].items()},flush=True)
