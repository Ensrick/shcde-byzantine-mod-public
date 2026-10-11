"""Regression for actual gear_kit NumPy triangle IDs reaching JSON evidence."""
from tempfile import TemporaryDirectory
from pathlib import Path
import json,numpy as np
from evidence import write_evidence
with TemporaryDirectory() as d:
 p=Path(d)/'probe.json';write_evidence(p,dict(ids=[np.int32(7)],flag=np.bool_(True),distance=np.float32(.125),matrix=np.eye(2),path=Path('fixture')))
 assert json.loads(p.read_text())==dict(ids=[7],flag=True,distance=.125,matrix=[[1.,0.],[0.,1.]],path='fixture')
 try:write_evidence(p,dict(distance=float('nan')))
 except ValueError:pass
 else:raise AssertionError('Nonfinite evidence passed')
print('PASS NumPy IDs/scalars/matrices serialize; nonfinite measurements rejected')
