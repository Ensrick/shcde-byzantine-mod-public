"""Isolated whole-action playback experiment: same H21 garment/body path.

Three actual samples per original source frame at 60 fps = 1.5x original
duration. Rebuild all source owners, pin goals and collider samples coherently,
then re-simulate actual Cloth. This is not smoothing saved solver output.
"""
from pathlib import Path
import sys,hashlib
base=Path(__file__).parent.parent
frozen=base/'cloth_native_r8h21.py';code=frozen.read_text(encoding='utf-8')
code=code.replace('assert clock_scale in [1,2,4]','assert clock_scale in [1,2,3,4]')
old='duration=source_duration*clock_scale;fps=source_fps*clock_scale'
assert code.count(old)==1
code=code.replace(old,'duration=source_duration*clock_scale;fps=60\nassert source_fps==30 and clock_scale==3')
old="WARM=60*clock_scale+3*duration if CYCLIC else 60*clock_scale"
assert code.count(old)==1;code=code.replace(old,'WARM=120+3*duration if CYCLIC else 120')
code += "\nreport['playback_time_scale']=1.5\nreport['effective_source_playback_fps']=20\nreport['scope']='Isolated coherent1.5x whole-action timing experiment. Same H21 pattern, pins, original body poses/path, protected equipment/materials and physical settings. Fresh native solve; no output smoothing/export/install.'\n(OUT/'report.json').write_text(json.dumps(report,indent=2))\n"
recipe=base/'cloth_return_r10.py';CLOTH_CLOCK_SCALE=3;COLLAR_REARWARD_M=0;MANTLE_SURFACE_BIND=False
# Recipe relies on repo-local helper resolution relative to the existing runner.
__file__=str(base/'run_frozen_cloth_recipe_r8.py')
exec(compile(code,str(frozen),'exec'),globals())
