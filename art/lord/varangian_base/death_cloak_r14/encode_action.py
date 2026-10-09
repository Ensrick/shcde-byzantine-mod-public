"""Encode complete325-frame action using the existing native image transport."""
from pathlib import Path
base=Path(__file__).parent.parent/'rear_cloth_r10/encode_action.py'
code=base.read_text()
assert code.count('181')==5 and code.count('182')==1
code=code.replace('181','325').replace('182','326')
exec(compile(code,str(base),'exec'),globals())
