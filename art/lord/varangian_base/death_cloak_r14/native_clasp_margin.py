"""Keep the supported garment; make its physical padding compatible with goals.

Actual displayed2mm shell, full649-sample acceptance gates and body remain.
Checkpoint raw review frames every10 clocks so failed phases are retained early.
"""
from pathlib import Path
import hashlib,json
base=Path(__file__).with_name('native_unified_clasp.py')
assert hashlib.sha256(base.read_bytes()).hexdigest()=='33d97ea8c8e776d1b84ca06ac6707e86204eab4c45e6a9669fe8028dba1c7b6e'
outer=base.read_text();marker='EFFECTIVE_RECIPE=code\n';assert outer.count(marker)==1
edits=[('ob.collision.thickness_outer=.010','ob.collision.thickness_outer=.002'),
 ('floor.collision.thickness_outer=.004','floor.collision.thickness_outer=.002'),
 ('c.distance_min=.005','c.distance_min=.002'),
 ('if f==lo:','if f>=lo and (f%10==0 or f==hi):'),
 ("checkpoint=out/'preview_120.npz'","checkpoint=out/f'preview_{f:03d}.npz'"),
 ("(out/'preview_120.json')","(out/f'preview_{f:03d}.json')"),
 ('Early raw native standing snapshot only; incomplete action, no quality approval','Raw native phase snapshot only; incomplete action, no quality approval')]
injection=f"for old,new in {edits!r}:\n assert code.count(old)==1,old\n code=code.replace(old,new)\n"
outer=outer.replace(marker,injection+marker)
exec(compile(outer,str(base),'exec'),globals())
report.update(physics_padding=dict(body_outer=.002,cloth_distance=.002,floor_outer=.002,display_shell=.002),
 supported_builder_sha256=hashlib.sha256(Path(__file__).with_name('native_unified_clasp.py').read_bytes()).hexdigest(),
 scope=report['scope']+' Physics margins2mm body/cloth/floor, preserving actual2mm displayed shell and every strict saved acceptance gate. Raw checkpoints retained every10 review clocks.')
(out/'report.json').write_text(json.dumps(report,indent=2))
