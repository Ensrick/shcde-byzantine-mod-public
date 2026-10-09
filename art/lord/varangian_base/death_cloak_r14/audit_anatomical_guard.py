"""Keep the saved-wall gate, now covering all116 actual garment supports."""
from pathlib import Path
import hashlib
base=Path(__file__).with_name('audit_saved_guard.py')
assert hashlib.sha256(base.read_bytes()).hexdigest()=='7500ab95baa2ea12205747b93ef0386dc5f4321c36c7752f5c82f14cfe39cc34'
code=base.read_text();assert code.count('assert len(ids)==39')==1
code=code.replace('assert len(ids)==39','assert len(ids)==116').replace('39 targets','116 targets')
exec(compile(code,str(base),'exec'),globals())
