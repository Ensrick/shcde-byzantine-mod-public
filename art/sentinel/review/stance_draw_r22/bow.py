"""Inextensible centreline bending with fixed string portions; no material claim."""
import numpy as np
from mathutils import Vector

class Bow:
    def __init__(self,sen):
        self.sen=sen
        self.original=np.array([sen.bow_pts[i] for i in range(len(sen.bow.data.vertices))])
        mats={i for i,m in enumerate(sen.bow.data.materials) if 'bow_wood' in m.name}
        ids=sorted({i for face in sen.bow.data.polygons if face.material_index in mats for i in face.vertices})
        assert len(ids)>0;self.wood=self.original[ids];self.parts={}
        data=sen.bow_reference
        for side,sgn in [('upper',1),('lower',-1)]:
            z=np.linspace(.10,.60,121);cent=[]
            for t in z:
                near=self.wood[np.argsort(abs(self.wood[:,2]-sgn*t))[:16]]
                cent.append((near[:,1].min()+near[:,1].max())*.5)
            y=np.array(cent)
            for _ in range(4):y[1:-1]=(y[:-2]+2*y[1:-1]+y[2:])/4
            c=np.column_stack([np.zeros(len(z)),y,sgn*z]);v=np.diff(c,axis=0);lens=np.linalg.norm(v,axis=1)
            lengths=np.r_[0,np.cumsum(lens)];s=lengths/lengths[-1]
            belly=np.array([(0,yy,zz) for zz,yy in data['belly'][side]])
            self.parts[side]={'sign':sgn,'c':c,'v':v,'length':lengths,'s':s,'belly':belly,
                             'tip':np.array(data['string_nocks'][0 if sgn==1 else 1])}
        self.rest_nock=np.array([0.,-sen.brace,float(sen.arrow_pass.z)])
        self.fixed_lengths={side:self.path(side,0.,self.rest_nock)[1] for side in self.parts}
        self.selection={'wood_vertices':len(ids),'total_vertices':len(self.original),'fixed_grip_vertices':int((abs(self.original[:,2])<=.10).sum()),
                        'string_portion_lengths_m':self.fixed_lengths,'centreline_segments_per_limb':120}
    def centres(self,side,beta):
        p=self.parts[side];u=(p['s'][:-1]+p['s'][1:])*.5;angle=beta*u**1.4;pivot=p['c'][0]
        v=p['v'];out=v.copy();co=np.cos(angle);si=np.sin(angle);sg=p['sign']
        out[:,1]=co*v[:,1]-sg*si*v[:,2];out[:,2]=sg*si*v[:,1]+co*v[:,2]
        c=np.vstack([pivot,pivot+np.cumsum(out,axis=0)])
        return c,beta*p['s']**1.4
    def deform(self,points,side,beta):
        points=np.asarray(points);p=self.parts[side];c,angles=self.centres(side,beta)
        z=points[:,2]*p['sign'];old_y=np.interp(z,p['c'][:,2]*p['sign'],p['c'][:,1])
        new_y=np.interp(z,p['c'][:,2]*p['sign'],c[:,1]);new_z=np.interp(z,p['c'][:,2]*p['sign'],c[:,2])
        angle=np.interp(z,p['c'][:,2]*p['sign'],angles);dy=points[:,1]-old_y
        dst=points.copy();dst[:,1]=new_y+np.cos(angle)*dy;dst[:,2]=new_z+p['sign']*np.sin(angle)*dy
        fixed=z<=.10;dst[fixed]=points[fixed]
        return dst
    @staticmethod
    def hull(points):
        h=[]
        for z,y in sorted(points):
            while len(h)>=2 and (h[-1][0]-h[-2][0])*(y-h[-2][1])-(h[-1][1]-h[-2][1])*(z-h[-2][0])<=0:h.pop()
            h.append((z,y))
        return h
    def path(self,side,beta,nock):
        p=self.parts[side];tip=self.deform([p['tip']],side,beta)[0];belly=self.deform(p['belly'],side,beta)
        lo,hi=sorted([nock[2],tip[2]])
        h=self.hull([(nock[2],nock[1]),(tip[2],tip[1])]+[(b[2],b[1]) for b in belly if lo<b[2]<hi])
        pts=[]
        for z,y in h:
            x=nock[0]*(tip[2]-z)/(tip[2]-nock[2]);pts.append(np.array([x,y,z]))
        # Both sorted hulls need reversal: upper tip -> nock, then nock ->
        # lower tip. Otherwise the lower half ends at the nock and disappears.
        pts=pts[::-1]
        return pts,sum(np.linalg.norm(b-a) for a,b in zip(pts,pts[1:]))
    def solve(self,nock):
        nock=np.asarray(nock,dtype=float);betas={};paths={};report={}
        for side in self.parts:
            target=self.fixed_lengths[side];lo=-.02;hi=1.5
            left=self.path(side,lo,nock)[1]-target;right=self.path(side,hi,nock)[1]-target
            if abs(left)<1e-6:beta=0.
            elif left*right>0:raise ValueError(f'Unreachable inextensible string: {side}, nock={nock}, residuals={left,right}')
            else:
                for _ in range(34):
                    mid=(lo+hi)/2;error=self.path(side,mid,nock)[1]-target
                    if error*left>0:lo=mid;left=error
                    else:hi=mid
                beta=(lo+hi)/2
            pts,length=self.path(side,beta,nock);c,_=self.centres(side,beta)
            old=np.linalg.norm(self.parts[side]['v'],axis=1);new=np.linalg.norm(np.diff(c,axis=0),axis=1)
            betas[side]=beta;paths[side]=pts
            report[side]={'bend_radians':beta,'string_length_m':float(length),'string_length_error_m':float(length-target),
                          'centreline_length_error_m':float(abs(old-new).max()),'tip':self.deform([self.parts[side]['tip']],side,beta)[0].tolist(),
                          'added_curvature_max_per_m':float(np.max(np.diff(beta*self.parts[side]['s']**1.4)/np.diff(self.parts[side]['length'])))}
        joined=paths['upper']+paths['lower'][1:];k=len(paths['upper'])-1
        assert np.linalg.norm(joined[k]-nock)<1e-8
        assert np.linalg.norm(joined[-1]-self.deform([self.parts['lower']['tip']],'lower',betas['lower'])[0])<1e-8
        assert abs(sum(np.linalg.norm(b-a) for a,b in zip(joined,joined[1:]))-sum(self.fixed_lengths.values()))<2e-6
        return betas,joined,k,report
    def apply(self,f):
        betas,pts,k,report=self.solve(f['bow'].inverted()@f['nock'])
        co=self.original.copy()
        for side,p in self.parts.items():
            ids=np.flatnonzero(co[:,2]*p['sign']>.10);co[ids]=self.deform(self.original[ids],side,betas[side])
        # Prepared vendor geometry exists only in this RAM review assembly.
        inv=self.sen.bow_mesh_frame.inverted();mesh=self.sen.bow.data
        for v,point in zip(mesh.vertices,co):v.co=inv@Vector(point)
        mesh.update()
        world=self.sen.H@f['bow'];b=self.sen.r22_api
        b.br.replace_mesh(self.sen.string,b.bs.string_bm([world@Vector(p) for p in pts],k,world.to_3x3()@Vector((1,0,0))))
        return report
