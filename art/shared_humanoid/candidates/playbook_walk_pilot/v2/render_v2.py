"""Reuse the V1 six-cycle and eight-facing renderer on the separate V2 blend."""

from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import render_review as review  # noqa: E402

review.BLEND=HERE/"Playbook_Walk_Contact_V2_CANDIDATE.blend"
review.REVIEW=HERE/"review"
review.ACTION="PILOT_Walk_Contact_SeamV2_Baked"
review.MOVIE=review.REVIEW/"v2_walk_six_cycles_30fps.mp4"
review.main()
