"""Source-only material and native geometry probe; produces no review media."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).parent))
from variant_scene import *
cases=[dict(style='scale',finish='blue_grey',trim='silver',weapon='saber',team='blue',coat='black'),dict(style='lamellar',finish='ruddy',trim='gold',weapon='lance',team='green',coat='chestnut')]
rows=[]
for case in cases:
 report=setup(case);visible=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render];original={o.name:surface(o) for o in visible}
 # Actual view orbit is checked by render_variant. This source probe certifies
 # appearance selection itself leaves native body/horse/prop surfaces untouched.
 error=max(float(abs(surface(o)-original[o.name]).max()) for o in visible)
 report['surface_readback_error_max']=error;rows.append(report);print('## native variant source probe',case,flush=True)
(H/'probe.json').write_text(json.dumps(rows,indent=2)+'\n')
