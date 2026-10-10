"""Measure actual physical attachment drift; nominal equality is not pinning."""
from pathlib import Path
import numpy as np,json,sys,hashlib
folder=Path(sys.argv[-1]);report=json.loads((folder/'report.json').read_text())
raw_file=folder/'raw_cloth.npz';assert hashlib.sha256(raw_file.read_bytes()).hexdigest()==report['raw_sha256']
raw=np.load(raw_file);fixture_file=folder.parent/'shoulder_v1/audited_target_fixture.npz'
assert hashlib.sha256(fixture_file.read_bytes()).hexdigest()=='2da92dbbd3c4f336ab82b603c83b243186fe1235c92c6a7336366752c8fcdd5b'
fixture=np.load(fixture_file);pins=fixture['pins'];assert np.array_equal(raw['pins'],pins)
positions=raw['positions'];targets=fixture['positions'];assert positions.shape==(444,2580,3) and targets.shape==(444,120,3)
delta=positions[:,pins]-targets;distance=np.linalg.norm(delta,axis=2)
clasp=[288,337,387,1172,1221,1318];indices=[pins.tolist().index(i) for i in clasp]
rows=[]
for frame in range(120,445):
 rows.append(dict(frame=frame,maximum_attachment_error_m=float(distance[frame-1].max()),maximum_clasp_error_m=float(distance[frame-1,indices].max())))
record=dict(candidate_sha256=report['candidate_sha256'],raw_sha256=report['raw_sha256'],frames=325,measured_all444_frames=True,attachments=120,clasp_indices=clasp,
 maximum_warmup_attachment_error_m=float(distance[:119].max()),maximum_review_attachment_error_m=float(distance[119:].max()),
 maximum_review_clasp_error_m=float(distance[119:,indices].max()),review_rows=rows,
 scope='Actual raw native world points versus exact nominal fixture. Elastic goals are not exact pins. Measurements only; no invented acceptable drift threshold or clasp appearance approval.')
(folder/'physical_attachment_drift.json').write_text(json.dumps(record,indent=2))
print('Measured actual elastic attachments; max review clasp drift',record['maximum_review_clasp_error_m'])
