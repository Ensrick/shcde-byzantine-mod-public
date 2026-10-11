"""Resume only a missing complete row after a scoped runner timeout."""
from pathlib import Path
O=Path(__file__).resolve().parent
code=(O/'search.py').read_text()
changes={"lower=np.array([-.40,.48,.60]);reference_upper=np.array([-.20,.13,1.98])":"lower=np.array([-.40,.65,1.00]);reference_upper=np.array([-.24,-.02,1.98])", "if lp[1]<.00":"if lp[1]<-.14", "range(6,43,2)":"range(6,61,2)", "range(-105,11,5)":"range(-105,31,5)", "O/'flank_search.json'":"O/'flank_search_c.json'", "allrows=[];began=time.time()":"allrows=json.loads((O/'flank_search_c.json').read_bytes())['records'];bank['records']=[r for r in bank['records'] if r['id'] not in {q['id'] for q in allrows}];began=time.time()"}
for old,new in changes.items():
 assert code.count(old)==1,old
 code=code.replace(old,new)
exec(compile(code,str(O/'search.py'),'exec'))
