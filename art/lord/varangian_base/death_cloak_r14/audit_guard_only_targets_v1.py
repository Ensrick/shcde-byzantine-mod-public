"""Reopen nominal elastic goals/controller and the proxy-clear V5 rest input."""
from pathlib import Path
base=Path(__file__).with_name('audit_fitted_native_setup_v1.py')
code=base.read_text()
edits=[('all(w==1 for w in weights.values())','all(abs(w-.999)<1e-7 and w**4<.999 for w in weights.values())'),
 ('cl.settings.quality==24','cl.settings.quality==48'),('rest_fit_v4/rest_fit.npz','rest_guard_fit_v5/rest_fit.npz'),
 ("kind='SAVED_FITTED_REST_EXACT_TARGET_EQUIVALENCE'","kind='SAVED_GUARD_FIT_ELASTIC_NOMINAL_TARGET_EQUIVALENCE'"),
 ('weights_all_one=True,pass_targets=True','weights_all_one=False,actual_goal_weight=.999,physical_pins_exact=False,pass_targets=True'),
 ('No repeated point-distance sweep claimed.','Actual .999 goals are elastic, not exact physical pins. Fitted input additionally passes the proposed thicker-proxy initial shell gate. No repeated point-distance sweep claimed.')]
for old,new in edits:
 assert code.count(old)==1,old
 code=code.replace(old,new)
exec(compile(code,str(base),'exec'),globals())
