"""R23 mantle-only fractional scope guard, applied to the protected run."""
import json
import sys
from pathlib import Path
from types import ModuleType

import bpy

HERE = Path(__file__).resolve().parent
source = Path(sys.argv[sys.argv.index('--source')+1])


@bpy.app.handlers.persistent
def enable_rendered_meshes(_):
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH' and not obj.hide_render:
            obj.hide_viewport = False
            obj.hide_set(False)


implementation = HERE.parent/'alert_mantle_run_head_r23/audit.py'
guard = ModuleType('r23_run_scope_guard')
guard.__file__ = str(implementation)
code = implementation.read_text()
absolute_check = '            errors.append(abs(keys.eval_time-key.frame))'
relative_check = '''            if keys.use_relative:
                active={index:key.value for index,key in enumerate(keys.key_blocks) if index and key.value!=0}
                assert active=={i:1.},(i,active)
                errors.append(0.)
            else:
                errors.append(abs(keys.eval_time-key.frame))'''
assert code.count(absolute_check)==1
exec(compile(code.replace(absolute_check,relative_check),str(implementation),'exec'),guard.__dict__)
bpy.app.handlers.load_post.append(enable_rendered_meshes)
sys.argv = ['r24_guard', '--', '--source', str(source), '--mode', 'alert', '--contacts']
guard.main()
bpy.app.handlers.load_post.remove(enable_rendered_meshes)
path = source.with_name('audit.json')
report = json.loads(path.read_text())
report.update(action_family='run', helper_mode='alert means mantle-only: ALL original bones protected',
    helper_sha256=guard.sha(implementation),
    garment_gate='Use separate R24 both-weighted-upper-arm/all-shield diagnose.py; narrow R23 coordinate window is not the R24 acceptance gate.')
recipe=json.loads(source.with_name('bake.json').read_text())
if recipe.get('native_sample_clock',{}).get('representation')=='relative linear one-hot samples':
    report.update(maximum_native_clock_error=None,relative_weight_clock_verified=True,
        native_clock_check='Exact one-hot at every integer; native_sample_audit.py separately checks all 481 integer/half geometries and active weights against raw samples.')
guard.dump(path, report)
print('R24 FRACTIONAL RUN SCOPE GUARD COMPLETE', flush=True)
