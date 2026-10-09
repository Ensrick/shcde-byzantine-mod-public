"""Compare the actual production and faster raster paths on current Vanguard geometry."""
import argparse, importlib.util, json, time
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('fast',H/'finish.py');f=importlib.util.module_from_spec(sp);sp.loader.exec_module(f)
ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();records=[]
for group in ('walk_javelin','walk_sword'):
    root=a.output/'raw/chevrons_white'/group;raw=json.loads((root/'frames.json').read_text(encoding='utf-8'))
    for row in raw['frames']:
        if row['phase'] not in (0,15,31):continue
        with np.load(root/row['shadow']) as d:p=d['pts32'].astype(float)/32;t=np.load(root/str(d['topology']))
        start=time.perf_counter();original=f.production.shadow_coverage(p,t,(384,384),3);old=time.perf_counter()-start
        start=time.perf_counter();fast=f.coverage(p,t,(384,384),3);new=time.perf_counter()-start
        assert np.array_equal(np.array(original),np.array(fast)),(group,row['key'],'raster pixels differ')
        cache=a.output/'coverage_probe_cache';one=f.cached(p,t,(384,384),3,cache);two=f.cached(p,t,(384,384),3,cache)
        assert np.array_equal(np.array(original),np.array(one)) and np.array_equal(np.array(one),np.array(two))
        records.append({'group':group,'key':row['key'],'originalSeconds':old,'candidateSeconds':new,'pixelsEqual':True,'cachedEqual':True})
        print('PASS identical shadow',group,row['key'],flush=True)
assert len(records)==48
(a.output/'coverage_equivalence.json').write_text(json.dumps({'cases':records,'passed':True,'coverage':'48 real Vanguard frames, two actions, start/mid/end, all eight facings; exact original raster, first cache and cache hit equality'},indent=2)+'\n',encoding='utf-8')
print('PASS48 real Vanguard coverage cases',flush=True)
