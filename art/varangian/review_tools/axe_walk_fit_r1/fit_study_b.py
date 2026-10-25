"""Replay the bounded study using a calibrated character-forward axis."""
import runpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import common
original=common.record
def scoped(name,value):
    assert name=='arm_study.json';original('arm_study_b.json',value)
common.record=scoped
runpy.run_path(str(common.H/'fit_study.py'),run_name='__main__')
