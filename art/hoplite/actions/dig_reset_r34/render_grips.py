"""One lower frontal close-up of the same saved initial hold.

The production material recipe is unchanged. This camera exposes the underside
of the left hand, which is occluded in the four whole-body review views.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_static

render_static.VIEW_OFFSETS['front'] = (0, -4, -.5)
render_static.main()
