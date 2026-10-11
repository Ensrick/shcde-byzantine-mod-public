"""Same constrained search with measured rear garment region (-0.14 < local Y)."""
from pathlib import Path
O=Path(__file__).resolve().parent
code=(O/'search.py').read_text()
changes={"lower=np.array([-.40,.48,.60]);reference_upper=np.array([-.20,.13,1.98])":"lower=np.array([-.40,.40,.60]);reference_upper=np.array([-.24,-.02,1.98])", "if lp[1]<.00":"if lp[1]<-.14", "O/'flank_search.json'":"O/'flank_search_b.json'"}
for old,new in changes.items():
 assert code.count(old)==1,old
 code=code.replace(old,new)
exec(compile(code,str(O/'search.py'),'exec'))
