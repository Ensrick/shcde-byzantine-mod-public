"""Offline timing/quality probe; never a production frame receipt."""
import sys,json,time
from pathlib import Path
import bpy
O=Path(__file__).resolve().parent;R=O.parents[2]
sys.path[:0]=[str(R/'art/hoplite/sprites'),str(R/'art/tools')]
import gear_kit as gk
original=gk.render_png;timings=[]
def timed(cam,path,resolution):
    path=Path(path);base=bpy.context.scene.cycles.samples
    samples=(8,16,64) if base!=1 else (1,)
    for count in samples:
        bpy.context.scene.cycles.samples=count
        dest=path if count in (1,64) else path.with_name(path.stem+f'_samples{count}.png')
        started=time.perf_counter();original(cam,dest,resolution)
        timings.append(dict(file=dest.name,samples=count,seconds=time.perf_counter()-started))
    bpy.context.scene.cycles.samples=base
gk.render_png=timed
source=(O/'render.py').read_text()
def replace_once(old,new):
    global source
    assert source.count(old)==1,old
    source=source.replace(old,new)
replace_once("times=[row['source_phases'][0]] if smoke else row['source_phases']","times=[row['source_phases'][0],row['source_phases'][len(row['source_phases'])//2]]")
replace_once("for facing in row['facings']:","for facing in (0,3):")
replace_once("('smoke' if smoke else 'raw')","'benchmark'")
replace_once("complete=not smoke","complete=False")
sys.argv=[str(O/'benchmark_render.py'),'--','standing_aim_0']
exec(compile(source,str(O/'render.py'),'exec'),dict(__name__='__main__',__file__=__file__))
(O/'_work/benchmark/timings.json').write_text(json.dumps(timings,indent=2)+'\n')
print('## BENCHMARK COMPLETE; production renderer and sources unchanged',flush=True)
