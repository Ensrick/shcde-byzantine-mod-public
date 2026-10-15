"""Archive this native source and complete review, then verify every entry."""
from pathlib import Path
H = Path(__file__).resolve().parent
source = H.parent / 'shoulder_follow/backup.py'
code = source.read_text(encoding='utf8')
replacements = [
    ('shoulder_follow_native_review_and_failures.zip', 'downward_current_native_and_review.zip'),
    ("glob('shoulder_*.log')", "glob('downward_*.log')"),
    ("glob('shoulder_*.err')", "glob('downward_*.err')"),
    ('Exact D source/media already in prior R115 verified forward-cuff backup; this checkpoint adds F, rejected E, retained failed recipes/logs, raw/decoded review and current checks. No game installation.',
     'Exact approved forward C preserved in its verified clasp backup d1f907d30e2a3ce8. This archive adds exact-compatible original downward current-fitting intermediate/final sources, receipts, actual full-action native renders/decoded media and saved checks. Original downward source remains pinned and unchanged; no game installation.'),
]
for old, new in replacements:
    assert code.count(old) == 1, (old, code.count(old))
    code = code.replace(old, new)
exec(compile(code, str(source), 'exec'), {'__file__': str(H/'backup.py'), '__name__':'__main__'})
