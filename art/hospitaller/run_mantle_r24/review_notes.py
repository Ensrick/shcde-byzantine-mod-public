"""Record explicitly opened evidence, not file existence as visual acceptance."""
import argparse
from pathlib import Path

from record_rejection import sha,write

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--opened',type=Path,nargs='+',required=True)
a=p.parse_args()
write(a.out,dict(date='2026-10-13',reviewer='Sol, parent self-review',candidate_sha256=sha(a.source),
    author_status='INSPECTION ONLY; input gates failed, author review pending',
    visual_correction_accepted=False,
    coverage='Opened every complete decoded chronology page: six-angle ON/OFF61, equipped front/right24fps97, shield-hidden front/left/right24fps97; full-resolution selected decoded poses. Not continuous playback or author acceptance.',
    findings=['Rendered shoulders/shield target checks clear at241 selected integer/half poses; this does not prove mantle coverage or overall quality.',
        'Full-resolution186 shows mantle rolling/riding upward toward collar and exposing upper arms. Numerical intersection clearance alone does not satisfy intended fit. Source wind/gait/head/gear/frozen cloak remain protected.',
        'Original absolute collision input source tracking fails2e-6 and Hips input does not envelope all selected skin. No release-cleared or in-game claim.',
        'Colour/lighting/mask transport and full decoded frame counts verified; old R21/R22/R23 media preserved. Alert unreviewed and unchanged.'],
    opened_evidence=[dict(path=str(x.resolve()),sha256=sha(x),opened=True) for x in a.opened]))
print('R24 EXPLICIT SELF-REVIEW RECORD',len(a.opened),flush=True)
