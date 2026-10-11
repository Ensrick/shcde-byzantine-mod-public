"""Freeze a separate diagnostic one-gait pilot from verified R96 recipes."""
from pathlib import Path
import json,hashlib,ast
H=Path(__file__).resolve().parent;R=H.parents[3];P=H.parent/'sprite_pilot_r96';W=H/'_work';W.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not (H/'recipe_sources.json').exists()
inputs=['render.py','finish.py','sprite_config.json','approved_sources.json']
pins={n:sha(P/n) for n in inputs}
for n in ['sprite_config.json','approved_sources.json']:(H/n).write_bytes((P/n).read_bytes())
def replace_once(t,old,new):
    assert t.count(old)==1,(old,t.count(old));return t.replace(old,new)
t=(P/'render.py').read_text()
t=t.replace('R96','R98')
t=replace_once(t,'range(0,128,4)','range(32)')
t=replace_once(t,"'slot':facing*16+j//2 if j%2==0 else None,'x_slot':str(facing*16+j//2)+'x' if j%2 else None", "'slot':(j//2)*8+facing if j%2==0 else None,'x_slot':str((j//2)*8+facing)+'x' if j%2 else None")
t=replace_once(t,"'status':'PROPOSED offline sprite pilot, not installed'","'status':'DIAGNOSTIC one-gait sampling; secondary-motion seam unresolved, not installed'")
t=replace_once(t,'rs.setup_render(cfg,64)','rs.setup_render(cfg,64)')
(H/'render.py').write_text(t)
t=(P/'finish.py').read_text()
t=replace_once(t,'# The raw pilot used face-major labels. Native Knight movement is phase-major:\n# base + phase*8 + facing. Preserve the raw receipt as RED evidence; correct\n# metadata only in this isolated finished pilot, never alter approved pixels.','# R98 emits native phase-major labels directly: base + phase*8 + facing.\n# Verify all primary/x labels; retain raw labels as a readback reference.\n# The one-gait secondary-motion seam remains a separate production blocker.')
t=replace_once(t,"assert red_mismatches==252,('unexpected raw metadata baseline',red_mismatches)","assert red_mismatches==0,('R98 renderer must emit native phase-major labels',red_mismatches)")
t=replace_once(t,'duration=100,loop=0','duration=[20,30]*16,loop=0')
t=replace_once(t,"'source_cycle_seconds':3.2","'source_cycle_seconds':0.8")
t=replace_once(t,"'status':'PROPOSED offline sprite pilot; visual review pending'","'status':'DIAGNOSTIC one-gait walk; seam review pending, no production promotion'")
(H/'finish.py').write_text(t)
(H/'progress.json').write_text(json.dumps({'stage':'one_gait_prepared','job':None,'completed':[],'pending':['native seam check','256 one-gait source snapshots/masks/shadows','whole eight-facing visual self-review','source secondary-motion loop/runtime route decision'],'limits':'No changed motion/physics or promotion/install. R97 awaits author separately.'},indent=2)+'\n')
(H/'recipe_sources.json').write_text(json.dumps({'parent_recipe_folder':P.relative_to(R).as_posix(),'parent_hashes':pins,'changes':'Native sample frames0..31 instead of0,4..124; correct phase-major labels directly; review timing800ms instead of3200ms. No 3D/source/physics changes.','source':next(x for x in json.loads((P/'approved_sources.json').read_text())['actions'] if x['action']=='walk')},indent=2)+'\n')
for p in H.glob('*.py'):ast.parse(p.read_text())
print('R98 prepared isolated32-phase one-gait diagnostic')
