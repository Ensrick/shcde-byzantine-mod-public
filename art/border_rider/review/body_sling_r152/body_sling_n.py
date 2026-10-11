"""R152N: ten-millimeter ribbon relief over the existing padded sleeve."""
from pathlib import Path
code=(Path(__file__).resolve().parent/'body_sling_m.py').read_text()
for old,new in {'signed<.0045':'signed<.0095','near+n*.005':'near+n*.010'}.items():
 assert old in code,old
 code=code.replace(old,new)
exec(compile(code,str(Path(__file__).resolve().parent/'body_sling_m.py'),'exec'))
