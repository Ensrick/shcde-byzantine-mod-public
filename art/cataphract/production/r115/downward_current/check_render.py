"""Exercise the saved native checker on the downward source and its own baseline."""
from pathlib import Path
H = Path(__file__).resolve().parent
source = H.parent / 'clasp_seating/check_render.py'
code = source.read_text(encoding='utf8')
replacements = [
    ("'_work/native_review_C'", "'_work/review_B'"),
    ("H.parent/'shoulder_follow/_work/candidate_torso.npz'", "H/'_work/current_torso.npz'"),
    ("'unchanged_F_torso_error_m'", "'unchanged_downward_torso_error_m'"),
    ("'Clasp saved C native material review'", "'Downward complete native review B'"),
    ("views={'close':((-.15,-.31,2.0),(0,1,-.12),.45,(448,448)), 'quarter':((-.15,-.31,2.0),(.65,1,-.12),.55,(448,448)), 'whole':((0,-.3,1.85),(0,1,-.12),1.25,(608,608))}",
     "views={'front_arms':((0,-.3,1.85),(0,1,-.12),1.25,(608,608)), 'quarter':((0,-.1,1.5),(-1.,.65,-.3),4.0,(640,640)), 'clasp':((-.15,-.31,2.0),(.65,1,-.12),.55,(448,448))}"),
    ("only clasp seating/depth changes, author pending", "approved source-local current appearance plus recomputed clasp; original downward attack and recovery unchanged, author pending"),
]
for old, new in replacements:
    assert code.count(old) == 1, (old, code.count(old))
    code = code.replace(old, new)
exec(compile(code, str(source), 'exec'), {'__file__': str(H / 'check_render.py'), '__name__': '__main__'})
