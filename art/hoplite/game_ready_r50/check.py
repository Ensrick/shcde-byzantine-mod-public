"""Complete decoded package checks with the R50 dense work bank and scales."""
from pathlib import Path
import sys
H=Path(__file__).resolve().parent;source=H.parent/'game_ready_r1/check.py';code=source.read_text(encoding='utf-8')
code=code.replace("'body_pikeman_dig':120","'body_pikeman_dig':480").replace("'body_pikeman_ladder':96}","'body_pikeman_ladder':96,'body_pikeman_attack':2304,'body_pikeman_combat':2304}")
code=code.replace("float(f'{64/.9:g}')","float(f'{64/(.9 if name==\"body_pikeman_ladder\" else .99):g}')")
exec(compile(code,str(source),'exec'),globals())
