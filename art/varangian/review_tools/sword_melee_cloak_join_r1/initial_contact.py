"""Bounded initial-state diagnostic; does not certify the full animation."""
from pathlib import Path
code=Path(__file__).with_name('check.py').read_text()
assert code.count('for f in range(163):')==1
assert code.count("record('native_checks.json',") == 1
code=code.replace('for f in range(163):','for f in range(1):').replace("record('native_checks.json',","record('initial_contact.json',").replace("'native_samples':163","'native_samples':1").replace("'frames':[0,162]","'frames':[0,0]")
exec(compile(code,str(Path(__file__).with_name('check.py')),'exec'))
