"""Controlled native timestep-resolution test on the120-support baseline.

Only Cloth quality24->96 changes. No collider expansion, changed pins, material,
body, hand, weapon, wind, mass or contact exception. Early actual contact stops
the trial instead of spending the full action on an already failed candidate.
"""
from pathlib import Path
import hashlib,json
base=Path(__file__).with_name('native_single_outward_helmet_v2.py')
code=base.read_text();baseline_sha=hashlib.sha256(base.read_bytes()).hexdigest()
marker='lord_outward_code=lord_outward_base.read_text()';assert code.count(marker)==1
edits=[('s.quality=24;s.mass=.05;', 's.quality=96;s.mass=.05;'),
       ("(out/'progress.json').write_text(json.dumps(observations,indent=2));print('## Unified cloak',f,hi,'pairs',sum(hits.values()),'z',round(float(q[:,2].min()),4),flush=True)",
        "(out/'progress.json').write_text(json.dumps(observations,indent=2));print('## Unified cloak',f,hi,'pairs',sum(hits.values()),'z',round(float(q[:,2].min()),4),flush=True)\n  if f>=lo and hits:\n   (out/'rejection.json').write_text(json.dumps(dict(state='REJECTED',frame=f,crossings=hits,reason='Higher-resolution native cloth still contacts actual body/gear'),indent=2))\n   raise RuntimeError('Native cloth contact gate failed; retained checkpoint and stopped')")]
code=code.replace(marker,f'lord_outward_edits.extend({edits!r})\n'+marker)
exec(compile(code,str(base),'exec'),globals())
assert s.quality==96 and abs(float(s.mass)-.05)<1e-8
report.update(native_quality_steps=96,baseline_quality_steps=24,baseline_adapter_sha256=baseline_sha,
    scope='Full connected native garment on unchanged120-support baseline; only physics quality24->96 changes. Same source/body/actions/goals/rest/colliders/margins/mass. Retained whole-cloth contact/preservation/visual gates. No projection/smoothing, exclusions, wind/noise, sprites or install.')
(out/'report.json').write_text(json.dumps(report,indent=2))
