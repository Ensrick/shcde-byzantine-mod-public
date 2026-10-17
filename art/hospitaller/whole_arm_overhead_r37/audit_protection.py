"""Same protected-source equality and native invalid-state fixtures as R36."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'overhead_cut_r36/audit_protection.py'
exec(compile(source.read_text(),str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
