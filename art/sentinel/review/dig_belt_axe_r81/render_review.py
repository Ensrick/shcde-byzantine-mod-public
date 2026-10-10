"""Use the pinned R79 Cycles/material/mask renderer, only new owned output."""
import hashlib, importlib.util, json
from pathlib import Path
H=Path(__file__).resolve().parent
RENDER=H.parent/'dig_back_shield_r79/render_review.py'
spec=importlib.util.spec_from_file_location('_r81_native_review',RENDER)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
m.H=H
m.main()
