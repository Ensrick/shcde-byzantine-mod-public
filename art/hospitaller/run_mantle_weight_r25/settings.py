"""R23 settings readback with one explicitly receipted mass change allowed."""
import json
import sys
from pathlib import Path

import bpy

HERE=Path(__file__).resolve().parent
source=Path(sys.argv[sys.argv.index('--source')+1])
out=Path(sys.argv[sys.argv.index('--out')+1])
implementation=HERE.parent/'alert_mantle_run_head_r23/settings.py'
code=implementation.read_text()
old="('settings',original.settings,candidate.settings,{'quality'})"
assert code.count(old)==1
scope=dict(__file__=str(implementation),__name__='r25_mass_readback')
exec(compile(code.replace(old,"('settings',original.settings,candidate.settings,{'quality','mass'})"),str(implementation),'exec'),scope)
trial=json.loads(source.with_name('bake.json' if source.name=='inspection_frozen.blend' else 'trial.json').read_text())
mass=trial.get('mantle_mass_trial',trial.get('mass'))
assert mass and mass['native_stage_sha256']=='8d4875719bd726c8647e0e377fd0ae0d7878a2903f3ed024e7b35531b2342d16'
assert scope['original'].settings.mass==mass['before']
assert scope['candidate'].settings.mass==mass['after']
assert abs(mass['after']-mass['before']*mass['multiplier'])<1e-6
report=scope['report']
report.update(mass_change=mass,mass_readback_matches_trial=True,helper_sha256=scope['sha'](implementation))
scope['dump'](out,report)
assert report['pass_scoped_settings']
print('R25 MASS-ONLY SETTINGS VERIFIED',mass['before'],mass['after'],flush=True)
