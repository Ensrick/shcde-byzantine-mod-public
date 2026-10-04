"""Downward branch of saved approved level motion inside the frozen R29 source."""
import importlib.util,json,math,sys
from pathlib import Path as FilePath
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=FilePath(__file__).resolve().parent;OUT=HERE/'out';OUT.mkdir(exist_ok=True)
BASE=HERE.parent/'stance_draw_r22'
def module(name,path):
    sp=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod);return mod
source_pk=module('r30_frozen_native',HERE.parent/'rear_foot_r27/package.py')
prior=source_pk.m;old=prior.old;c=prior.c
c.HERE=HERE;c.OUT=OUT;c.SOURCE=HERE.parent/'recurve_unwind_r29/Sentinel_Recurve_Opening_R29.blend'
c.a.HERE=HERE;c.a.OUT=OUT;c.a.r18.CANDIDATE=c.SOURCE;c.a.r18.r17.HERE=HERE
FPS=60;ACTION='Sentinel_Downward_Bow_R30';CANDIDATE=HERE/(ACTION+'.blend')
AIM_SECONDS=.6;PITCH_DEG=-20.
def write(name,data):(HERE/name).write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
bow_module=module('r30_approved_bow',HERE.parent/'recurve_unwind_r29/bow.py')
def setup():
    sen=prior.setup();sen.flex=bow_module.Bow(sen);return sen
class Path:
    def __init__(self,sen):
        self.sen=sen;original=prior.Path(sen)
        self.source_times=original.times[:]
        self.anchor=round(self.source_times[19]*FPS)/FPS
        self.times=[t+(AIM_SECONDS if t>self.anchor else 0) for t in self.source_times]
        self.duration=original.duration+AIM_SECONDS
        self.rows=original.rows
        f=self.source_sample(self.anchor)
        direction=(f['bow']@sen.arrow_pass-f['nock']).normalized()
        self.axis=direction.cross(Vector((0,0,1))).normalized()
    def source_time(self,t):
        return t if t<=self.anchor else self.anchor if t<=self.anchor+AIM_SECONDS else t-AIM_SECONDS
    def source_sample(self,t):
        rig=self.sen.rig;previous=rig.animation_data.action
        try:
            rig.animation_data.action=bpy.data.actions[prior.ACTION]
            return source_pk.native(self.sen,t)
        finally:rig.animation_data.action=previous
    def weight(self,t,phase):
        if t<=self.anchor:return 0.
        if t<self.anchor+AIM_SECONDS:return c.bs.smooth((t-self.anchor)/AIM_SECONDS)
        return 1. if phase<=26 else 1-c.bs.smooth(min(1.,(phase-26)/4))
    def sample(self,t):
        t=max(0.,min(self.duration,t));f=self.source_sample(self.source_time(t));p=f['pose']
        before=p.m['hand_l'].copy();weight=self.weight(t,f['source_phase'])
        # Connected torso bend, keeping the complete shoulder/arm/head assembly.
        for name,fraction in [('spine_01',.4),('spine_02',.35),('spine_03',.25)]:
            p.rotate(name,Quaternion(self.axis,math.radians(PITCH_DEG*weight*fraction)))
        p=c.br.Pose(self.sen.rig).fk({n:Matrix.LocRotScale(*mat.decompose()) for n,mat in p.basis().items()})
        delta=p.m['hand_l']@before.inverted()
        f['bow']=delta@f['bow'];f['nock']=delta@f['nock']
        if f['arrow'] is not None:f['arrow']=delta@f['arrow']
        f.update(pose=p,time_s=t,phase=int(round(t*FPS))+1,aim_weight=weight,source_time_s=self.source_time(t))
        return f
def render(sen,f,label,angle,native=False):
    previous=prior.prior.source.OUT;prior.prior.source.OUT=OUT
    try:prior.prior.source.render(sen,f,label,angle,native)
    finally:prior.prior.source.OUT=previous
def proof():
    sen=setup();path=Path(sen)
    front=sen.H.to_3x3()@sen.chest_front(path.rows[20]['pose']);zero=-90-math.degrees(math.atan2(front.y,front.x))
    for t in [path.anchor,path.anchor+.3,path.anchor+.6,path.times[20],path.times[25],path.times[28],path.duration]:
        f=path.sample(t)
        for label,angle in [('proof_close',45),('proof_front',zero),('proof_side',zero-90)]:render(sen,f,label,angle)
    write('proof_times.json',{'source_sha256':c.shot.sha(c.SOURCE),'anchor_s':path.anchor,'aim_seconds':AIM_SECONDS,'duration_s':path.duration,'phase_times_s':path.times})
if __name__=='__main__':{'proof':proof}[sys.argv[sys.argv.index('--')+1]]()
