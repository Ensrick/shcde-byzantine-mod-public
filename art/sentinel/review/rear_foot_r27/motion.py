"""Complete current shot with foot-to-foot line aligned to the shooting profile."""
import importlib.util,json,math,sys
from pathlib import Path as FilePath
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
HERE=FilePath(__file__).resolve().parent;OUT=HERE/'out';OUT.mkdir(exist_ok=True)
BASE=HERE.parent/'stance_draw_r22'
def module(name,path):
    sp=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
prior=module('r27_frozen_r24',HERE.parent/'step_arrow_r24/motion.py');old=prior.old;c=prior.c
c.HERE=HERE;c.OUT=OUT;c.SOURCE=HERE.parent/'profile_stance_r26/Sentinel_Profile_Stance_Bow_R26.blend'
c.a.HERE=HERE;c.a.OUT=OUT;c.a.r18.CANDIDATE=c.SOURCE;c.a.r18.r17.HERE=HERE
FPS=60;ACTION='Sentinel_Rear_Foot_Bow_R27';CANDIDATE=HERE/(ACTION+'.blend')
RIGHT_STEP=Vector((.324,.482,0));LEFT_SHIFT=Vector((.005,-.012,0));SUPPORT=Vector((.170,.2625,-.070))
def write(name,data):(HERE/name).write_text(json.dumps(data,indent=2)+'\n')
def setup():return prior.setup()
class Path(prior.Path):
    def sample(self,t):
        f=super().sample(t);p=f['pose'];phase=f['source_phase']
        step=c.bs.smooth((phase-1)/5) if phase<=6 else 1. if phase<=26 else 1-c.bs.smooth((phase-26)/6)
        lift=math.sin(math.pi*(phase-1)/5) if phase<=6 else math.sin(math.pi*(phase-26)/6) if phase>=26 else 0.
        lift*=lift # Zero landing/liftoff slope, including the native plant join.
        shift=(SUPPORT-Vector((.012,-.065,-.020)))*step
        p.apply('pelvis',Matrix.Translation(shift));f['bow'].translation+=shift;f['nock']+=shift
        if f['arrow'] is not None:f['arrow'].translation+=shift
        for side in 'lr':
            base=self.rows[0]['pose'];foot=p.m['foot_'+side].copy()
            foot.translation=base.head('foot_'+side)+(RIGHT_STEP if side=='r' else LEFT_SHIFT)*step+Vector((0,0,(.055 if side=='r' else .008)*lift))
            # The visible boot's toe direction guides the knee bend plane;
            # a left pivot accommodates the stance turn without advancing it.
            toe_local=base.m['foot_'+side].inverted().to_3x3()@(base.head('ball_'+side)-base.head('foot_'+side))
            pole=foot.to_3x3()@toe_local;pole.z=0;pole.normalize()
            short,bend=c.br.hinge_limb(p,'thigh_'+side,'calf_'+side,foot.translation,pole,self.signs['thigh_'+side])
            assert short<1e-5,('right-step reach',t,side,short)
            p.set('foot_'+side,Matrix.Translation(p.head('foot_'+side))@foot.to_3x3().to_4x4())
        f['pose']=c.br.Pose(self.sen.rig).fk({n:Matrix.LocRotScale(*mat.decompose()) for n,mat in p.basis().items()})
        return f
def render(sen,f,label,angle,native=False):
    root=prior.source;previous=root.OUT;root.OUT=OUT
    try:root.render(sen,f,label,angle,native)
    finally:root.OUT=previous
def proof():
    sen=setup();path=Path(sen);records=[]
    front=sen.H.to_3x3()@sen.chest_front(path.rows[20]['pose']);zero=-90-math.degrees(math.atan2(front.y,front.x))
    for phase in (1,2,3,4,5,6,9,16,21,26,28,30,32):
        t=path.times[phase-1];f=path.sample(t)
        for label,angle in [('proof_close',45),('proof_front',zero),('proof_side',zero-90)]:render(sen,f,label,angle)
        records.append({'phase':phase,'time_s':t,'feet':{s:list(f['pose'].head('foot_'+s)) for s in 'lr'}})
    write('proof_metrics.json',{'source_sha256':c.shot.sha(c.SOURCE),'samples':records})
if __name__=='__main__':{'proof':proof}[sys.argv[sys.argv.index('--')+1]]()
