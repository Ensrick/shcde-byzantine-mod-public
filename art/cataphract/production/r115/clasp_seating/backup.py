"""Use the existing private readback-verified native and evidence checkpoint."""
from pathlib import Path
H=Path(__file__).resolve().parent;source=H.parent/'shoulder_follow/backup.py';code=source.read_text(encoding='utf8')
changes=[('shoulder_follow_native_review_and_failures.zip','clasp_seating_native_review_and_trials.zip'),("glob('shoulder_*.log')","glob('clasp_*.log')"),("glob('shoulder_*.err')","glob('clasp_*.err')"),('Exact D source/media already in prior R115 verified forward-cuff backup; this checkpoint adds F, rejected E, retained failed recipes/logs, raw/decoded review and current checks. No game installation.','Exact F source/media already in verified R115 shoulder backup037d94bca52f57c8. This checkpoint adds saved clasp C, static A/surface B trials, failed diagnostics, full native/decoded review and checks; no game installation.')]
for old,new in changes:
 assert code.count(old)==1,(old,code.count(old));code=code.replace(old,new)
exec(compile(code,str(source),'exec'),{'__file__':str(H/'backup.py'),'__name__':'__main__'})
