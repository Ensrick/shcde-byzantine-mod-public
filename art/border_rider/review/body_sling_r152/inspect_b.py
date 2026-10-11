from pathlib import Path
O=Path(__file__).resolve().parent
code=(O/'inspect.py').read_text()
for old,new in {"for y in (.22,.36,.48):":"for y in (.36,.48,.60):","z=1.05;":"z=1.20;","range(4,33,2)":"range(4,41,2)","O/'upright_probe.json'":"O/'upright_probe_b.json'"}.items():
 assert code.count(old)==1,old
 code=code.replace(old,new)
exec(compile(code,str(O/'inspect.py'),'exec'))
