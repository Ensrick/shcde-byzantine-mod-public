"""Narrow refinement around measured B two-phase bow clearance failure."""
import ast
from pathlib import Path
O=Path(__file__).resolve().parent;text=(O/'probe_B.py').read_text()
old='for amount,lateral in ((.15,0),(.34,0),(.24,-.10),(.24,.10),(.34,-.10),(.34,.10),(.34,-.20),(.34,.20),(.44,-.10),(.44,.10)):'
assert text.count(old)==1
text=text.replace(old,'for amount,lateral in ((.34,.20),(.34,.25),(.34,.30),(.28,.25),(.28,.30),(.24,.25)):')
text=text.replace("'probe_B.json'","'probe_C.json'").replace("'selection_B.json'","'selection_C.json'").replace('## R159 B','## R159 C')
ast.parse(text);dest=O/'probe_C.py';assert not dest.exists();dest.write_text(text)
print('Prepared narrow C refinement.')
