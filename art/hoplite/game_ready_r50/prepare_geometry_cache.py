"""Expose proven-identical canonical geometry to the established paint cache."""
import hashlib, json, sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2]
data=json.loads((H/'inputs.json').read_bytes());OUT=Path(data['external_out'])
proof=json.loads((OUT/'geometry_equivalence.json').read_bytes())
assert proof['passed'] and proof['sources']==data['patterns']
groups=list(json.loads((H/'sprite_config.json').read_bytes())['blocks'])
count=0
for beard in data['beards']:
    for group in groups:
        folder=OUT/'render/scalloped_star'/beard/'raw'/group
        if '--partial' in sys.argv and not (folder/'frames.json').exists():continue
        doc=json.loads((folder/'frames.json').read_bytes())
        assert doc['base_sha256']==data['patterns']['scalloped_star']['sha256']
        for row in doc['frames']:
            p=ROOT/'art/hoplite/actions'/row['source']['source']
            assert hashlib.sha256(p.read_bytes()).hexdigest()==row['source']['sha256']
            assert (folder/row['shadow']).is_file()
        (folder/'geometry.json').write_text(json.dumps({'records':doc['frames'],'source_base_sha256':doc['base_sha256'],'equivalence_proof':str(OUT/'geometry_equivalence.json'),'native_pixels_unchanged':True},indent=1)+'\n')
        count+=len(doc['frames'])
print('CANONICAL GEOMETRY CACHE READY',count,'frames; beauty and masks still render independently',flush=True)
