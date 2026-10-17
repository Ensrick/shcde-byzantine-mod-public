"""Same equipped native surfaces, guards and overhead test as rejected R36."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'overhead_cut_r36/audit_motion.py'
exec(compile(source.read_text(),str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
