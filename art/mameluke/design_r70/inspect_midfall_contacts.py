"""Focused unchanged production crossing checker; exact saved candidate."""
from pathlib import Path
H=Path(__file__).resolve().parent;p=H/'check_equipped.py';t=p.read_text()
start=t.index('phases=');end=t.index('\n',start)
t=t[:start]+'phases=[25+i/2 for i in range(25)]'+t[end:]
t=t.replace("'equipped_check_progress.json'","'midfall_contact_progress.json'")
t=t.replace("'probe_equipped_checks.json' if probe else 'equipped_saved_checks.json'","'midfall_contact_checks.json'")
exec(compile(t,str(p),'exec'))
