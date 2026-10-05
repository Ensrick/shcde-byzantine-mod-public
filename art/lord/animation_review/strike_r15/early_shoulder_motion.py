"""Separate early shoulder/chest turn hypothesis; no production rig changes."""
from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('coordinated_motion.py');code=p.read_text()
code=code.replace('targets_delayed.json','targets_early_shoulder.json')
code=code.replace('Lord_R15_Coordinated_Motion_Probe','Lord_R15_Early_Shoulder_Motion_Probe')
code=code.replace('coordinated_motion_report.json','early_shoulder_motion_report.json')
code=code.replace('coordinated_motion_near_misses_','early_shoulder_motion_near_misses_')
exec(compile(code,str(p),'exec'))
