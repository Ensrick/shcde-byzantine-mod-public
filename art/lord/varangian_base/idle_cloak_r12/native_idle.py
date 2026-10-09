"""New gravity-only idle cloth solve, preserving approved body and action.

Reuse the frozen R12 native recipe; copied clock runs at60Hz with3 warmup
cycles. No wind, noise or new joint poses. Shoulder seam is sewn separately
after inspecting the native result. Original source never saved over.
"""
import bpy,hashlib,json
from pathlib import Path
here=Path(__file__).parent;source=Path(bpy.data.filepath)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(source)=='2fd94bb2515b67b03f05ad78de2809ab3c440d466a1c8ee527f8394b4c0fb3c7'
recipe=here.parent/'rear_cloth_r10/reference_recipe_r12.py'
assert sha(recipe)=='59cd7ead890f51307dfe17a3227b97ce072d56285bba13ad851f60dc3350d7a3'
code=recipe.read_text()
for old,new in [("P=Path(__file__).parent;","P=Path(__file__).parent.parent;"),
 ("CYCLIC='Walk' in SOURCE.stem","CYCLIC=True"),('s.air_damping=1;','s.air_damping=3;'),
 ('OUT.mkdir(parents=True);',"OUT.mkdir(parents=True);(OUT/'effective_recipe.py').write_text(EFFECTIVE_CODE);")]:
 assert code.count(old)==1,(old,code.count(old));code=code.replace(old,new)
CLOTH_CLOCK_SCALE=2;COLLAR_REARWARD_M=.045;HEADWIND_STRENGTH=0.;EFFECTIVE_CODE=code
exec(compile(code,str(recipe),'exec'),globals())
report.update(wrapper_sha256=sha(__file__),frozen_native_recipe_sha256=sha(recipe),effective_recipe_sha256=hashlib.sha256(code.encode()).hexdigest(),action='Approved rest idle; cloak only',scope='New gravity-only native idle cloth with unchanged approved body/equipment; no wind/noise, no source promotion or install.')
(OUT/'report.json').write_text(json.dumps(report,indent=2));print('## Idle native solve complete',OUT,flush=True)
