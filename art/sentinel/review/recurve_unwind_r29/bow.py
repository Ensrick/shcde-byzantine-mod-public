"""Progressive working-recurve opening, preserving each centreline segment."""
import importlib.util
from pathlib import Path
import numpy as np
sp=importlib.util.spec_from_file_location('r29_base_bow',Path(__file__).resolve().parent.parent/'stance_draw_r22/bow.py')
base=importlib.util.module_from_spec(sp);sp.loader.exec_module(base)
class Bow(base.Bow):
    def __init__(self,sen):
        self.opening=0.;super().__init__(sen)
        self.full_depth=.6234224583607377
    def centres(self,side,beta):
        p=self.parts[side];v=p['v'];sg=p['sign'];u=(p['s'][:-1]+p['s'][1:])*.5
        rest=np.unwrap(np.arctan2(-v[:,1],sg*v[:,2]))
        # Draw opens reverse-curved portions into one progressive bending arc.
        # Full profile has positive signed curvature; preserve the grip tangent.
        target=rest[0]+beta*u**1.1
        angle=(1-self.opening)*beta*u**1.4+self.opening*(target-rest)
        co=np.cos(angle);si=np.sin(angle);out=v.copy()
        out[:,1]=co*v[:,1]-sg*si*v[:,2];out[:,2]=sg*si*v[:,1]+co*v[:,2]
        pivot=p['c'][0];centres=np.vstack([pivot,pivot+np.cumsum(out,axis=0)])
        vertex_angles=np.r_[0.,(angle[:-1]+angle[1:])*.5,angle[-1]]
        return centres,vertex_angles
    def solve(self,nock):
        if hasattr(self,'full_depth'):
            t=np.clip((-float(nock[1])+self.rest_nock[1])/(self.full_depth+self.rest_nock[1]),0.,1.)
            self.opening=float(t*t*(3-2*t))
        # The new complete-convex profile needs a larger total tangent turn
        # than the old S profile. Explicit new bracket; string tolerance stays.
        nock=np.asarray(nock,dtype=float);betas={};paths={};report={}
        for side,p in self.parts.items():
            target=self.fixed_lengths[side];lo=-.02;hi=3.
            left=self.path(side,lo,nock)[1]-target;right=self.path(side,hi,nock)[1]-target
            if abs(self.path(side,0.,nock)[1]-target)<1e-6:beta=0.
            elif left*right>0:raise ValueError(f'Unreachable fixed string with opened limbs: {side}, {left,right}')
            else:
                for _ in range(36):
                    mid=(lo+hi)/2;error=self.path(side,mid,nock)[1]-target
                    if error*left>0:lo=mid;left=error
                    else:hi=mid
                beta=(lo+hi)/2
            points,length=self.path(side,beta,nock);centres,_=self.centres(side,beta)
            betas[side]=beta;paths[side]=points
            report[side]={'bend_radians':beta,'string_length_m':float(length),'string_length_error_m':float(length-target),'centreline_length_error_m':float(abs(np.linalg.norm(np.diff(centres,axis=0),axis=1)-np.linalg.norm(p['v'],axis=1)).max()),'tip':self.deform([p['tip']],side,beta)[0].tolist()}
        for side in self.parts:
            centres,_=self.centres(side,betas[side]);delta=np.diff(centres,axis=0)
            theta=np.unwrap(np.arctan2(-delta[:,1],self.parts[side]['sign']*delta[:,2]))
            report[side]['opening_fraction']=self.opening
            report[side]['negative_turn_radians']=float(np.maximum(-np.diff(theta),0).sum())
            report[side]['curvature_max_per_m']=float(np.max(np.abs(np.diff(theta)/np.diff(self.parts[side]['length'][:-1]))))
        points=paths['upper']+paths['lower'][1:];k=len(paths['upper'])-1
        assert np.linalg.norm(points[k]-nock)<1e-8
        assert abs(sum(np.linalg.norm(b-a) for a,b in zip(points,points[1:]))-sum(self.fixed_lengths.values()))<2e-6
        return betas,points,k,report
