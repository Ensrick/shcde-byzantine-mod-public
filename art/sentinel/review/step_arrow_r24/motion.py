"""Bounded supported step and connected hand/arrow placement over full R23."""
import importlib.util,json,math,sys
from pathlib import Path as FilePath
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
HERE=FilePath(__file__).resolve().parent;OUT=HERE/'out';OUT.mkdir(exist_ok=True)
BASE=HERE.parent/'stance_draw_r22'
def module(name,path):
    sp=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
source=module('r24_frozen_r23',HERE.parent/'bow_continuity_r23/motion.py');old=source.old;c=source.c
c.HERE=HERE;c.OUT=OUT;c.SOURCE=HERE.parent/'bow_continuity_r23/Sentinel_Continuous_Bow_R23.blend'
c.a.HERE=HERE;c.a.OUT=OUT;c.a.r18.CANDIDATE=c.SOURCE;c.a.r18.r17.HERE=HERE
FPS=60;ACTION='Sentinel_Step_Arrow_R24';CANDIDATE=HERE/(ACTION+'.blend')
STEP_EXTRA=Vector((.045,-.130,0))
def write(name,data):(HERE/name).write_text(json.dumps(data,indent=2)+'\n')
def setup():return source.setup()
class Path(source.Path):
    def __init__(self,sen):
        super().__init__(sen)
        f=super().sample(self.times[8])
        self.arrow_mount=f['pose'].m['hand_r'].inverted()@f['arrow']
    def sample(self,t):
        f=super().sample(t);p=f['pose'];phase=f['source_phase']
        step=c.bs.smooth((phase-1)/5) if phase<=6 else 1. if phase<=26 else 1-c.bs.smooth((phase-26)/6)
        feet={s:p.m['foot_'+s].copy() for s in 'lr'};feet['l'].translation+=STEP_EXTRA*step
        support=Vector((.012,-.065,-.020))*step
        p.apply('pelvis',Matrix.Translation(support))
        f['bow'].translation+=support;f['nock']+=support
        if f['arrow'] is not None:f['arrow'].translation+=support
        for side,foot in feet.items():
            pole=p.head('calf_'+side)-(p.head('thigh_'+side)+p.head('foot_'+side))/2
            short,bend=c.br.hinge_limb(p,'thigh_'+side,'calf_'+side,foot.translation,pole,self.signs['thigh_'+side])
            assert short<1e-5,('step reach',t,side,short)
            p.set('foot_'+side,Matrix.Translation(p.head('foot_'+side))@foot.to_3x3().to_4x4())
        # The source hand stays anatomically natural. A nock held between the
        # fingers pivots while the arm brings it to the bow; independently
        # interpolating its hand-local orientation made that shaft droop.
        # Preserve the actual palm contact and aim at the actual moving rest.
        if 5.5<phase<9 and f['arrow'] is not None:
            palm=(p.m['hand_r']@self.sen.sock_r).translation
            target=(f['bow']@self.sen.arrow_pass-palm).normalized()
            current=f['arrow'].to_3x3().col[2].normalized()
            weight=c.bs.smooth(min(1.,max(0.,(phase-5.5)/1.25)))
            direction=Quaternion((1,0,0,0)).slerp(current.rotation_difference(target),weight)@current
            offset=.05*(1-c.bs.smooth(min(1.,max(0.,(phase-6)/3))))
            f['arrow']=c.bs.frame_z(palm-direction*offset,direction,c.bs.ARROW_ROLL,c.bs.UP)
        p=c.br.Pose(self.sen.rig).fk({n:Matrix.LocRotScale(*mat.decompose()) for n,mat in p.basis().items()})
        f['pose']=p
        return f
def render(sen,f,label,angle,native=False):
    prior=source.OUT;source.OUT=OUT
    try:source.render(sen,f,label,angle,native)
    finally:source.OUT=prior
def proof():
    sen=setup();path=Path(sen);front=sen.H.to_3x3()@sen.chest_front(path.rows[20]['pose']);zero=-90-math.degrees(math.atan2(front.y,front.x));records=[]
    for phase in (1,5.5,6,6.5,7,7.5,8,8.5,9,16,21,28,32):
        t=path.times[-1] if phase==32 else path.times[int(phase)-1]+(phase-int(phase))*(path.times[int(phase)]-path.times[int(phase)-1]);f=path.sample(t)
        for label,angle in [('proof_close',45),('proof_left',zero+90)]:render(sen,f,label,angle)
        p=f['pose'];records.append({'phase':phase,'time_s':t,'feet':{s:list(p.head('foot_'+s)) for s in 'lr'},'wrist_r_deg':c.br.wrist_bend(p,'r',sen.grip['r']['straight']),'arrow':c.shot.plain(f['arrow'])})
    write('proof_metrics.json',{'source_sha256':c.shot.sha(c.SOURCE),'samples':records})
if __name__=='__main__':{'proof':proof}[sys.argv[sys.argv.index('--')+1]]()
