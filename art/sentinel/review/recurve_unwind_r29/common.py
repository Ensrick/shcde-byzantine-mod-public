"""Exact saved R28 body/prop channels, with only a scoped bow deformation law."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent;OUT=HERE/'out';OUT.mkdir(exist_ok=True)
def module(name,p):
    sp=importlib.util.spec_from_file_location(name,p);v=importlib.util.module_from_spec(sp);sp.loader.exec_module(v);return v
pk=module('r29_source_package',HERE.parent/'upward_shot_r28/package.py');m=pk.m;c=m.c
bm=module('r29_bow',HERE/'bow.py')
SOURCE=m.CANDIDATE;SOURCE_ACTION=m.ACTION;ACTION='Sentinel_Recurve_Opening_R29';CANDIDATE=HERE/(ACTION+'.blend')
c.SOURCE=SOURCE;c.a.r18.CANDIDATE=SOURCE;c.HERE=HERE;c.OUT=OUT;c.a.HERE=HERE;c.a.OUT=OUT;c.a.r18.r17.HERE=HERE
def write(name,d):(HERE/name).write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
FPS=60;old=m.old;Path=m.Path
def setup(candidate=None):
    if candidate is not None:c.a.r18.CANDIDATE=CANDIDATE if candidate else SOURCE
    chosen=c.a.r18.CANDIDATE==CANDIDATE
    sen=m.setup();sen.flex=bm.Bow(sen);sen.rig.animation_data.action=bpy.data.actions[ACTION if chosen else SOURCE_ACTION]
    return sen
def sample(sen,t):return pk.native(sen,t)
def render(sen,f,name,angle,native=False):
    prev=m.prior.prior.source.OUT;m.prior.prior.source.OUT=OUT
    try:m.prior.prior.source.render(sen,f,name,angle,native)
    finally:m.prior.prior.source.OUT=prev
def proof():
    sen=setup(False);times=[0.,1.,1.5,2.05,2.65,2.8,3.3,3.916666666666667]
    records=[]
    for t in times:
        f=sample(sen,t)
        for name,angle in [('proof_close',45),('proof_front',0),('proof_side',90)]:render(sen,f,name,angle)
        records.append({'time_s':t,'nock_local':list(f['bow'].inverted()@f['nock']),'mechanics':sen.flex.solve(f['bow'].inverted()@f['nock'])[3]})
    write('proof_metrics.json',{'source_sha256':c.shot.sha(SOURCE),'samples':records})
if __name__=='__main__':proof()
