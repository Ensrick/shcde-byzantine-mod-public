"""Frozen recipe entry; preserves failed first trial, never overwrites its media."""
from pathlib import Path
import sys,importlib.util
H=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('fit',H/'fit_failed_collar_only.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);sys.modules['fit']=module
source=(H/'trial_collar_only_preserved.py').read_text().replace("design_r90/trial'","design_r90/reproduced_first_trial'")
exec(compile(source,str(H/'trial_collar_only_preserved.py'),'exec'))
