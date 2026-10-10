"""Resolution-only retry on the retained elastic-goal/fitted-rest trial.

The prior trial reduces helmet contacts but fails at140. Increase quality24->48
without loosening contacts, margins or garment attachment drift requirements.
"""
from pathlib import Path
import hashlib,json
base=Path(__file__).with_name('native_soft_goals_v1.py')
baseline_sha=hashlib.sha256(base.read_bytes()).hexdigest()
code=base.read_text()
marker='edits=['
assert code.count(marker)==1
code=code.replace(marker,"edits=[('s.quality=24;s.mass=.05;', 's.quality=48;s.mass=.05;'),",1)
exec(compile(code,str(base),'exec'),globals())
assert s.quality==48
report.update(native_quality_steps=48,baseline_quality_steps=24,
              baseline_elastic_adapter_sha256=baseline_sha,
              scope=report['scope']+' Only native quality24->48 differs from the rejected elastic-goal trial. No rejection gate is loosened.')
(out/'report.json').write_text(json.dumps(report,indent=2))
