"""Render one full approved appearance layer at the native sprite camera."""

from hashlib import file_digest
import json
from pathlib import Path
import sys
from time import perf_counter


HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'r164'
sys.path.insert(0, str(HERE.parent / 'r172'))
from variant_pass_probe import setup
from render_pass_probe import Passes


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def main():
    output, action, axis, key = sys.argv[sys.argv.index('--') + 1:]
    output = Path(output).resolve()
    plan = json.loads((HERE.parent/'r166/plan.json').read_bytes())
    options = plan[dict(coat='coats', shield='shields')[axis]]
    if not output.is_relative_to((HERE.parent/'r172/_work').resolve()) or output.name != 'pixels' or key not in options:
        raise ValueError('Unknown appearance or unowned output')
    row = next(r for r in plan['actions'] if r['id'] == action)
    layer = 'lower' if axis == 'coat' else 'upper'
    output.mkdir(exist_ok=False)
    started = perf_counter()
    if key == options[0]:
        from render_pass_probe import source_setup
        source = BASE/'render.py'
        sys.argv = ['blender', '--', action, 'smoke']
        scope = {'__file__': str(source)}
        exec(source_setup()[0], scope)
        material = {'approved_base': True}
    else:
        scope = setup(axis, key, action)
        material = scope['variant_report']
    setup_seconds = perf_counter() - started
    render = Passes(scope, output)
    # Base layers are rendered again for timing. Keep approved lighting and
    # sample settings and include the separate shield weight pass in timings.
    passes = [layer+'_beauty']
    if axis == 'shield' or key == options[0]:
        passes.append(layer+'_id')
    phases = list(range(row['samples']))
    if action.startswith('moving_aim_') and layer == 'lower':
        if row['samples'] != 64:
            raise ValueError('Moving horse sampling contract changed')
        phases = phases[::2]
    timings = {}
    rows = []
    for name in passes:
        start = perf_counter()
        for phase in phases:
            render.prepare_pass('baseline', name, phase)
            for facing in row['facings']:
                rows.append(render.render('baseline', name, phase, facing))
        timings[name] = dict(wall_seconds=perf_counter()-start,
                             still_seconds=sum(r['render_seconds'] for r in rows if r['pass_name']==name))
    scope['lv'].restore(scope['original_camera'])
    if digest(scope['path']) != row['candidate_sha256']:
        raise ValueError('Approved scene changed during render')
    result = dict(schema='border-rider-timed-layer/1', action=action, axis=axis, key=key,
                  layer=layer, source_sha256=row['candidate_sha256'], material=material,
                  source_recipe_sha256=digest(BASE/'render.py'), worker_sha256=digest(Path(__file__)),
                  setup_seconds=setup_seconds, passes=timings, phases=phases, facings=row['facings'],
                  wall_seconds=perf_counter()-started, rows=rows)
    (output/'PROBE.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')


if __name__ == '__main__':
    main()
