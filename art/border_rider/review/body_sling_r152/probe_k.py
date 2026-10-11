from pathlib import Path
O=Path(__file__).resolve().parent;code=(O/'probe_b.py').read_text()
for old,new in {'body_sling_b as sling':'body_sling_k as sling','R152B PROBE':'R152K PROBE',"O/'probe_b.json'":"O/'probe_k.json'"}.items():
 assert old in code,old
 code=code.replace(old,new)
exec(compile(code,str(O/'probe_b.py'),'exec'))
