"""One reference correction: lower LEFT hand, preserve down-facing elbow guide."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_reference_landmarks_af.py').read_text()
s=s.replace("Vector((.13,-.43,.755))", "Vector((.20,-.40,.665))")
s=s.replace('fresh_end_grip_af','fresh_end_grip_ag').replace('reference_landmarks_af_refused','reference_landmarks_ag_refused')
(H/'build_reference_landmarks_ag.py').write_text(s,encoding='utf-8')
