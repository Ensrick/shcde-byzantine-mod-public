"""Handle originals with no collision modifier/settings without fabricating one."""
from pathlib import Path
import hashlib
base=Path(__file__).with_name('audit_collider_response.py')
assert hashlib.sha256(base.read_bytes()).hexdigest()=='2de57c36681aec3275b3fbd283a5b6956d2cdb64c05cd88ff6ee7d831e292d52'
code=base.read_text()
for old,new in [('original_normal_response=original.collision.use_normal','original_normal_response=(original.collision.use_normal if original.collision else None)'),
 ('settings_separately_owned=ob.collision.as_pointer()!=original.collision.as_pointer()','settings_separately_owned=(original.collision is None or ob.collision.as_pointer()!=original.collision.as_pointer())')]:
 assert code.count(old)==1;code=code.replace(old,new)
exec(compile(code,str(base),'exec'),globals())
