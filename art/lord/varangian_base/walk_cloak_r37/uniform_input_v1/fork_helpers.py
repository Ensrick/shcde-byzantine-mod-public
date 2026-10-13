"""Fork frozen R36 checks for the new grid, without editing old evidence."""
from pathlib import Path
import hashlib
import json

OWN=Path(__file__).resolve().parent
OLD=OWN.parents[1]/'walk_cloak_r36/attachment_review'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

assert sha(OLD/'contact_gate_bilinear.py')=='9a1b9e80d970affd33a489fcb38f0ce7c4e6ca7fefda16632ad39d6876ac219b'
text=(OLD/'contact_gate_bilinear.py').read_text()
for a,b in [('60x73','88x37'),('rows0..36','rows0..18'),('row36-to37','row18-to19'),
            ('4380-vertex','3256-vertex'),('ROWS, COLS = 60, 73','ROWS, COLS = 88, 37'),
            ('UPPER_INTERVALS = 36','UPPER_INTERVALS = 18'),
            ('R36_PINS = np.array([0, 2, 34, 36, 38, 40, 70, 72], dtype=np.int64)',
             'R36_PINS = np.array([0, 1, 17, 18, 19, 20, 35, 36], dtype=np.int64)\nR37_PINS = R36_PINS'),
            ('pin_index_remapped=True','pin_index_remapped=False'),
            ('fitted pin positions','fitted pin positions'),
            ('Lord_R36_Native_Cloth_Solver','Lord_R37_Native_Cloth_Solver'),
            ('R36 cloak','R37 uniform cloak')]:
    assert a in text,a
    text=text.replace(a,b)
target=OWN/'contact_gate_uniform.py';assert not target.exists()
target.write_text(text,encoding='utf-8')
gate_sha=sha(target)
text=(OLD/'fixed_triangle_connectivity.py').read_text()
for a,b in [('import contact_gate_bilinear as cg','import contact_gate_uniform as cg'),
            ("GATE_SHA = '9a1b9e80d970affd33a489fcb38f0ce7c4e6ca7fefda16632ad39d6876ac219b'",
             "GATE_SHA = '"+gate_sha+"'"),
            ('faces.shape == (4248, 4)','faces.shape == (3132, 4)'),
            ('faces.max() < 4380','faces.max() < 3256'),
            ('bilinear input quads','uniform input quads')]:
    assert a in text,a
    text=text.replace(a,b)
target=OWN/'fixed_triangle_connectivity.py';assert not target.exists()
target.write_text(text,encoding='utf-8')
print(json.dumps({'gate':gate_sha,'fixed':sha(target),'files':str(OWN)},indent=2))
