"""Use the frozen R8 bounded FK fitter for a new static lower-carry target."""
from pathlib import Path
import sys
F=Path(__file__).resolve();ROOT=F.parent;HERE=ROOT/sys.argv[1]
source=ROOT.parent/'fists_r8/fit_alignment.py';code=source.read_text()
code=code.replace("HERE=Path(__file__).resolve().parent/'aligned'",'HERE=F.parent/sys.argv[1]')
code=code.replace("(HERE.parent.parent/'arm_foundation_r7/fit.py')", "(F.parent.parent/'arm_foundation_r7/fit.py')")
exec(compile(code,str(source),'exec'))
