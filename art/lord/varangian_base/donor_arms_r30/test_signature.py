"""Actual captured signature serialization RED, stable boundary GREEN."""
import json,copy,sys
from pathlib import Path
from stable_signature import canonical_signature,differences
root=Path('C:/CodexArtBackups/lord-varangian/donor_arms_r30')
saved=json.loads((root/'baseline_v1/signature.json').read_text())
live=copy.deepcopy(saved);names=[]
for name,row in live['meshes'].items():
    if row['shape_keys'] is not None:
        row['shape_keys']=[tuple(k) for k in row['shape_keys']];names.append(name)
legacy=[n for n in live['meshes'] if live['meshes'][n]!=saved['meshes'][n]]
assert set(legacy)==set(names) and len(names)==10
assert canonical_signature(live)==saved
assert all(not v for v in differences(live,saved).values())
for field in ['co','weights']:
    probe=copy.deepcopy(live);probe['meshes'][names[0]][field]='deliberately_changed'
    assert differences(probe,saved)['meshes']==[names[0]]
probe=copy.deepcopy(live);probe['meshes'][names[0]]['shape_keys'][0]=(probe['meshes'][names[0]]['shape_keys'][0][0],'deliberately_changed')
assert differences(probe,saved)['meshes']==[names[0]]
out=Path(sys.argv[1]);out.mkdir(exist_ok=False)
(out/'tests.json').write_text(json.dumps(dict(status='PASS JSON serialization regression',legacy_false_differences=legacy,stable_roundtrip_exact=True,raw_coordinate_weight_and_key_mutations_rejected=True,scope='Actual captured signatures; serialization/compare helper only, no native load or model mutation.'),indent=2))
print('PASS 10 actual shape-key signatures survive serialization; genuine mutations still rejected')
