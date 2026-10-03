"""R21 scoped whole-body shot and inextensible bow review adapter."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;OUT=HERE/'out';OUT.mkdir(exist_ok=True)
ART=HERE.parents[2];SOURCE=HERE.parent/'border_shot_r20/Sentinel_Border_Rider_Shot_R20.blend'
sp=importlib.util.spec_from_file_location('sentinel_r21_r20',HERE.parent/'border_shot_r20/adapt.py')
a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
a.HERE=HERE;a.OUT=OUT;a.r18.CANDIDATE=SOURCE
br=a.br;bs=a.bs;shot=a.shot
def write(name,data):a.write(name,data)
def setup():return a.setup()
def source_frames(sen):
    data=json.loads((HERE.parent/'border_shot_r20/frames.json').read_text())
    return [{**f,'pose':br.Pose(sen.rig).fk({n:Matrix(m) for n,m in f['basis'].items()}),'bow':Matrix(f['bow']),
             'arrow':Matrix(f['arrow']) if f['arrow'] else None,'nock':Vector(f['nock'])} for f in data['frames']]
def inspect():
    sen=setup();fs=source_frames(sen)
    report={'source_sha256':shot.sha(SOURCE),'bow_vertices':len(sen.bow.data.vertices),
            'bow_materials':[m.name for m in sen.bow.data.materials],
            'bow_frame':shot.plain(bs.SOL_BOW),'nocks':shot.plain(sen.ends),'brace_m':sen.brace,'phases':[]}
    for f in fs:
        p=f['pose'];n=f['bow'].inverted()@f['nock']
        report['phases'].append({'phase':f['phase'],'nock_bow_local':list(n),'chest_front':list(sen.chest_front(p)),
                                'pelvis':shot.plain(p.m['pelvis']),'feet':{s:shot.plain(p.m['foot_'+s]) for s in 'lr'}})
    write('source_inspection.json',report)
    for phase in (1,9,16,21):print('## SOURCE NOCK',phase,report['phases'][phase-1]['nock_bow_local'],flush=True)
if __name__=='__main__':inspect()
