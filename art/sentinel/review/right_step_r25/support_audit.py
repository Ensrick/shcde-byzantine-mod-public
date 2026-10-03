"""Actual native half-frame plant/return checks before costly equipped audit."""
import importlib.util,json
from pathlib import Path
from mathutils import Vector
import bpy
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r25_support',HERE/'package.py');pk=importlib.util.module_from_spec(sp);sp.loader.exec_module(pk);m=pk.m;c=m.c
def main():
    c.a.r18.CANDIDATE=m.CANDIDATE;sen=m.setup();sen.rig.animation_data.action=bpy.data.actions[m.ACTION];path=m.Path(sen)
    reference=path.sample(path.times[5])['pose'];records=[]
    for j in range(399):
        t=j/120;f=pk.native(sen,t);p=f['pose']
        records.append({'time_s':t,'phase':f['source_phase'],'feet':{s:list(p.head('foot_'+s)) for s in 'lr'}})
    planted={s:max((Vector(r['feet'][s])-reference.head('foot_'+s)).length for r in records if path.times[5]<=r['time_s']<=path.times[25]) for s in 'lr'}
    closing={s:(Vector(records[-1]['feet'][s])-Vector(records[0]['feet'][s])).length for s in 'lr'}
    assert max(planted.values())<1e-4,planted
    assert max(closing.values())<2e-5,closing
    m.write('support_audit.json',{'candidate_sha256':c.shot.sha(m.CANDIDATE),'native_samples':399,'sample_fps':120,'planted_ankle_max_drift_m':planted,'closing_ankle_error_m':closing,'limits':'Actual native ankle positions at integer and half frames. Nonempty evaluated sole geometry and equipped contacts are checked separately.'})
    print('## R25 native support',planted,closing,flush=True)
if __name__=='__main__':main()
