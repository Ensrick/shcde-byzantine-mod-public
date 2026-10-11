"""Second independent trial from frozen R89, adjoining neck rim included."""
from pathlib import Path
H=Path(__file__).resolve().parent
source=(H/'trial.py').read_text().replace("design_r90/trial'","design_r90/trial_join'")
exec(compile(source,str(H/'trial.py'),'exec'))
