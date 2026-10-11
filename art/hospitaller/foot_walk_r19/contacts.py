"""Separate native cloth surface from post-modifier visible contact evidence."""
import argparse
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import *

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--frames',type=int,nargs='+',default=[121,131,141,151,161])
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
r=json.loads(a.source.with_name('bake.json').read_text())
assert sha(a.source)==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
body=bpy.data.objects['Foot R1 | body']
body.hide_viewport=False
body.hide_set(False)
rows=[]
for f in a.frames:
    frame(f)
    surfaces={'body':fit.evaluated(body)}
    for side in ('Left','Right'):
        selected=prior.regions.selection(body,[side+'Arm',side+'ForeArm',side+'Hand'],.35)
        assert selected[2]['vertices']>30
        surfaces[side]=selected[:2]
    for g in r['garments']:
        obj=bpy.data.objects[g['display']]
        obj.hide_viewport=False
        obj.hide_set(False)
        enabled=[m for m in obj.modifiers if m.show_viewport]
        row=dict(frame=f,role=g['role'],post_modifiers=[])
        for m in enabled:
            row['post_modifiers'].append(dict(name=m.name,type=m.type,
                settings={k:getattr(m,k) for k in ('factor','iterations','levels','thickness','vertex_group') if hasattr(m,k)}))
        visible=fit.evaluated(obj)
        row['visible']={n:len(fit.crossings(*visible,*mesh)) for n,mesh in surfaces.items()}
        for m in enabled:
            m.show_viewport=False
        fit.update()
        raw=fit.evaluated(obj)
        row['raw']={n:len(fit.crossings(*raw,*mesh)) for n,mesh in surfaces.items()}
        for m in enabled:
            m.show_viewport=True
        fit.update()
        rows.append(row)
        print('CLOTH SURFACE',f,g['role'],row['raw'],row['visible'],flush=True)
dump(a.out,dict(candidate_sha256=sha(a.source),rows=rows,
    scope='Sampled actual body/arms, native versus displayed surfaces; not a continuous containment certificate.'))
