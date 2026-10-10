"""Independent complete raw444-frame measurement against original43 target paths."""
from pathlib import Path
base=Path(__file__).with_name('audit_elastic_drift_v1.py');code=base.read_text()
changes=[
 ("pins=fixture['pins'];assert np.array_equal(raw['pins'],pins)","pins=raw['pins'];assert len(pins)==43 and report['pins']==43\nselection=[fixture['pins'].tolist().index(i) for i in pins]"),
 ("targets=fixture['positions'];assert positions.shape==(444,2580,3) and targets.shape==(444,120,3)","targets=fixture['positions'][:,selection];assert positions.shape==(444,report['cloth_vertices'],3) and targets.shape==(444,43,3)"),
 ('attachments=120','attachments=43'),
 ('Elastic goals are not exact pins. Measurements only; no invented acceptable drift threshold or clasp appearance approval.',
  'All444 raw physical points measured against original43 target trajectories; require maximum error below1micrometre. Numerical rigid following does not establish clasp appearance or complete visual approval.'),
 ("(folder/'physical_attachment_drift.json').write_text", "assert report['physical_pins_exact'] and float(distance.max())<1e-6\nrecord.update(pass_fixed_following=True,maximum_all444_error_m=float(distance.max()))\n(folder/'physical_attachment_drift.json').write_text"),
 ('Measured actual elastic attachments; max review clasp drift','Measured actual fixed43 attachments; max review clasp drift')]
for old,new in changes:
    assert code.count(old)==1,old;code=code.replace(old,new)
exec(compile(code,str(base),'exec'),globals())
