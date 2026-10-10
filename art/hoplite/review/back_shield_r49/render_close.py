"""Existing Hoplite native renderer with one explicit rear-quarter review camera."""
import importlib.util,math
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3]
spec=importlib.util.spec_from_file_location('_r49_hoplite_native',ROOT/'art/hoplite/actions/dig_equipped_shared_r48/render_motion.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
m.VIEW_OFFSETS['back34']=(4/math.sqrt(2),4/math.sqrt(2),0)
m.main()
