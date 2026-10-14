"""Complete quarter-clock pre-key guard; sparse C probe missed four bow contacts."""
import ast
from pathlib import Path
O=Path(__file__).resolve().parent;text=(O/'probe_C.py').read_text()
old='for amount,lateral in ((.34,.20),(.34,.25),(.34,.30),(.28,.25),(.28,.30),(.24,.25)):'
assert text.count(old)==1;text=text.replace(old,'for amount,lateral in ((.34,.30),(.34,.38),(.34,.42)):')
old='phases=sorted(set([691+2*i for i in range(60)]+[810]+[f+d for f in failed for d in (-.25,0,.25)]))'
assert text.count(old)==1;text=text.replace(old,'phases=[691+i/4 for i in range(477)]')
text=text.replace("'probe_C.json'","'probe_D.json'").replace("'selection_C.json'","'selection_D.json'").replace('## R159 C','## R159 D')
text=text.replace('Actual production rigid GeometryNodes shaft at all previous failed quarter phases and neighbors plus every2frames; full saved audit required.','Actual production rigid GeometryNodes shaft at all477 valid quarter phases. Complete saved-source audit still required.')
ast.parse(text);dest=O/'probe_D.py';assert not dest.exists();dest.write_text(text)
print('Prepared D full477-phase pre-key guard including actual bow.')
