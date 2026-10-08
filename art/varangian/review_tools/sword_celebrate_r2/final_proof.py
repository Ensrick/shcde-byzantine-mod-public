import runpy,sys
from pathlib import Path
old=sys.argv[:]
try:
 sys.argv+= ['proof','final_proof'];runpy.run_path(str(Path(__file__).absolute().parent/'render.py'),run_name='__main__')
finally:sys.argv=old
