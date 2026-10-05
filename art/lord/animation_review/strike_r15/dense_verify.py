"""Reopen the denser trial at quarter-frame intervals; no relaxed thresholds."""
from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('analytic_motion_verify.py');code=p.read_text()
changes=[
 ('analytic_motion_report.json','dense_motion_report.json'),
 ('targets_forward.json','targets_early_shoulder.json'),
 ('analytic_motion_verification.json','dense_motion_verification.json'),
 ('np.arange(0,44.01,.5)','np.arange(0,44.01,.25)'),
 ("phase0=meta['samples'][int(f)]['phase'];phase1=meta['samples'][min(44,int(f)+1)]['phase'];phase=phase0+(phase1-phase0)*(f%1)","phase0=meta['samples'][int(f*2)]['phase'];phase1=meta['samples'][min(88,int(f*2)+1)]['phase'];phase=phase0+(phase1-phase0)*(f*2%1)"),
 ('if delta>=15:','if delta>=7.5:'),
 ('half-frame jump','quarter-frame jump'),
 ('max_half_frame_joint_step_deg','max_quarter_frame_joint_step_deg'),
 ('89 reopened half-frame poses','177 reopened quarter-frame poses')]
for old,new in changes:
 assert old in code,old
 code=code.replace(old,new)
exec(compile(code,str(p),'exec'))
