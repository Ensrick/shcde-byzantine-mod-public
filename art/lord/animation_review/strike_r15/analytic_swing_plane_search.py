"""Audition the follow-through angle with actual torso motion included.

The earlier world-space endpoint prescribed the entire weapon turn separately
from the body. These smaller arm-relative turns retain the trunk's contribution
and keep the native grip/hinge/contact bounds; no constraint widening is used.
"""
from pathlib import Path
p=Path(__file__).with_name('analytic_goal_search.py')
REGION_TRIALS=[(160,-.26,.30),(140,-.26,.30),(160,-.30,.30),(140,-.22,.30)]
REGION_RESULT='analytic_swing_plane_report.json'
exec(compile(p.read_text(),str(p),'exec'))
