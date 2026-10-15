"""Existing actual equipped audit, with this donor's 72-frame time domain."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'foot_byzantine_attacks_r28/audit_motion.py'
code=source.read_text()
edits={'min(192.,':'min(float(len(source_rows)-1),','*192))':'*(len(source_rows)-1)))'}
for before,after in edits.items():
    assert code.count(before)==1
    code=code.replace(before,after)
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='r29_equipped_audit'))
