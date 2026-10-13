"""R23 mantle-only fractional scope guard, applied to the protected run."""
import importlib.util
import json
import sys
from pathlib import Path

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
spec = importlib.util.spec_from_file_location('r23_run_scope_guard', implementation)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)
bpy.app.handlers.load_post.append(enable_rendered_meshes)
sys.argv = ['r24_guard', '--', '--source', str(source), '--mode', 'alert', '--contacts']
guard.main()
bpy.app.handlers.load_post.remove(enable_rendered_meshes)
path = source.with_name('audit.json')
report = json.loads(path.read_text())
report.update(action_family='run', helper_mode='alert means mantle-only: ALL original bones protected',
    helper_sha256=guard.sha(implementation),
    garment_gate='Use separate R24 both-weighted-upper-arm/all-shield diagnose.py; narrow R23 coordinate window is not the R24 acceptance gate.')
guard.dump(path, report)
print('R24 FRACTIONAL RUN SCOPE GUARD COMPLETE', flush=True)
