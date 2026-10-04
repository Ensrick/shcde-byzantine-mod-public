"""R65: working recurves unroll and reverse curvature under draw.

Equipment only. Exact R63 arm/horse/shield poses and R64 arrowhead preserved.
"""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import bow_flex_r64 as previous
c=previous.c;base=previous.base
OUT=HERE.parents[1]/'review/bow_unroll_r65'

class UnrollingBow(previous.FlexBow):
    def __init__(self,obj):
        self.unroll=0
        super().__init__(obj)
        self.obj.data.name='BR_R65_Unrolling_Private_Bow'

    def bent_line(self,sign,alpha):
        source=self.lines[sign];steps=np.diff(source,axis=0)
        lengths=np.linalg.norm(steps,axis=1);arc=np.r_[0,np.cumsum(lengths)]
        original=np.unwrap(np.arctan2(steps[:,1],steps[:,0]))
        u=arc[:-1]/arc[-1]
        # At brace use the human-authored recurve exactly. Under full draw,
        # remove its reversals and use one distributed arc across the whole
        # limb. Source-length segments and transported sections never stretch.
        tangent=(1-self.unroll)*original+self.unroll*original[0]-alpha*(2*u-u*u)
        delta=np.column_stack((np.cos(tangent),np.sin(tangent)))*lengths[:,None]
        new=np.vstack((source[0],source[0]+np.cumsum(delta,axis=0)))
        old_t=np.gradient(source,axis=0);new_t=np.gradient(new,axis=0)
        angle=np.arctan2(new_t[:,1],new_t[:,0])-np.arctan2(old_t[:,1],old_t[:,0])
        return new,angle

    def apply(self,f):
        active=9<=f['p']<=21
        nock=f['bow_m'].inverted()@f['nock'] if active else self.rest_nock
        # Unroll continuously with the real approved draw-hand position.
        u=float(np.clip((-nock.y-.139)/(.527090847-.139),0,1)) if active else 0
        self.unroll=u*u*(3-2*u)
        report=super().apply(f)
        report['bend_parameter_deg']=report.pop('extra_limb_rotation_deg')
        report['unroll_fraction']=self.unroll
        alpha=math.radians(report['bend_parameter_deg'])
        outer={};max_turn=0
        for sign in (1,-1):
            line,rot=self.bent_line(sign,alpha);step=np.diff(line,axis=0)
            theta=np.unwrap(np.arctan2(step[:,1],step[:,0]));turn=np.diff(theta)
            outer[str(sign)]=float(np.degrees(np.maximum(turn[int(len(turn)*.65):],0).sum()))
            max_turn=max(max_turn,float(np.degrees(np.abs(rot).max())))
        report['outer_reverse_turn_deg']=outer
        report['max_source_segment_rotation_deg']=max_turn
        if f['p'] in (20,21):assert max(outer.values())<.01,outer
        return report

def setup():
    s=c.old.setup();s['mount']=Matrix.Translation((0,-.055,0))@s['mount']
    flex=UnrollingBow(s['stage'].kit['bow']);flex.string=s['string'];s['flex']=flex
    s['source_arrow']=s['arrow'].data;previous.arrowhead(s['arrow']);return s

def apply(s,i,rows):
    source=c.old.apply(s,i);f=c.r62.restore(s,source,rows[i]);c.fit.apply_frame(s,f)
    report=s['flex'].apply(f);bpy.context.view_layer.update();return f,report

if __name__=='__main__':
    s=setup();rows=json.loads((c.OUT/'fit_probe.json').read_text());out=[]
    for i in (8,15,17,20,21,27,31):
        f,r=apply(s,i,rows);r['shield_contacts']=c.old.contacts(s);out.append(r);print('## R65',r,flush=True)
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'geometry_probe.json').write_text(json.dumps(out,indent=2))
