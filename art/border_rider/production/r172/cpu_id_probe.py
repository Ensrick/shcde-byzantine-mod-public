"""Twelve matched native lower-mask renders with a one-thread CPU worker."""
import json
from hashlib import sha256
from pathlib import Path
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from render_pass_probe import BASE, Passes


def main():
    args=sys.argv[sys.argv.index('--')+1:]
    destination=Path(args[0]).resolve()
    if destination.name!='pixels' or not destination.is_relative_to((HERE/'_work').resolve()):
        raise ValueError('Unexpected diagnostic output')
    destination.mkdir(exist_ok=False)
    path=BASE/'render.py'
    original=path.read_text(encoding='utf8')
    first=original.index("prefs=bpy.context.preferences.addons['cycles']")
    last=original.index('times=[row',first)
    end=original.index("benchmark='benchmark' in args")
    setup=(original[:first]+"sc.cycles.device='CPU';sc.render.threads_mode='FIXED';sc.render.threads=1;cam=rs.Camera(cfg)\n"
           +original[last:end])
    sys.argv=['blender','--','moving_aim_0','smoke']
    began=perf_counter()
    scope={'__file__':str(path)}
    exec(compile(setup,str(path),'exec'),scope)
    runner=Passes(scope,destination)
    rows=[]
    elapsed={}
    for arm in ('baseline','combined_id'):
        started=perf_counter()
        if arm=='combined_id':
            runner.colored_ids()
        runner.prepare_pass(arm,'lower_id',0)
        for direction in (0,1,3,4,5,7):
            rows.append(runner.render(arm,'lower_id',0,direction))
        elapsed[arm]=perf_counter()-started
    if scope['sha'](scope['path'])!=scope['row']['candidate_sha256']:
        raise ValueError('Approved scene changed')
    receipt=dict(schema='border-rider-r172-cpu-id-probe/1', action='moving_aim_0', phase=0, rows=rows,
                 wall_seconds=elapsed, whole_seconds=perf_counter()-began,
                 scene_sha256=scope['row']['candidate_sha256'], worker_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                 complete_action=False, installed=False)
    (destination/'PROBE.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    main()
