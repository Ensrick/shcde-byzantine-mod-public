"""Reopen the saved elastic-goal setup; certify nominal targets, not physical pins."""
from pathlib import Path
import hashlib
base=Path(__file__).with_name('audit_fitted_native_setup_v1.py')
code=base.read_text()
old='all(w==1 for w in weights.values())'
assert code.count(old)==1
code=code.replace(old,'all(abs(w-.999)<1e-7 and w**4<.999 for w in weights.values())')
code=code.replace("kind='SAVED_FITTED_REST_EXACT_TARGET_EQUIVALENCE'","kind='SAVED_ELASTIC_GOAL_NOMINAL_TARGET_EQUIVALENCE'")
code=code.replace('weights_all_one=True,pass_targets=True','weights_all_one=False,actual_goal_weight=.999,physical_pins_exact=False,pass_targets=True')
code=code.replace('No repeated point-distance sweep claimed.','Actual goal weights .999 are elastic; physical attachment drift must be measured independently. No repeated point-distance sweep claimed.')
exec(compile(code,str(base),'exec'),globals())
