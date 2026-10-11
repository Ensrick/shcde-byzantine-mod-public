"""Keep the exact completed forward source; add the separately completed rear."""
from pathlib import Path
O=Path(__file__).resolve().parent
code=(O/'build.py').read_text()
changes={"assert not dest.exists();rows=json.loads((O/'chosen.json').read_bytes())['records']":"assert dest.exists();previous=json.loads(dest.read_bytes())['sources'];rows=[r for r in json.loads((O/'chosen.json').read_bytes())['records'] if r['id'] not in {p['id'] for p in previous}]", "results=[]":"results=list(previous)"}
for old,new in changes.items():
 assert code.count(old)==1,old
 code=code.replace(old,new)
exec(compile(code,str(O/'build.py'),'exec'))
