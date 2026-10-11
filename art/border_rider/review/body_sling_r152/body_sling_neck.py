"""Route over the inner right shoulder, clear of the moving shoulder joint."""
from pathlib import Path
_folder=Path(__file__).resolve().parent
exec(compile((_folder/'body_sling_l.py').read_text(),str(_folder/'body_sling_l.py'),'exec'))
for _name in ('h','i','j','k','l'):
 _path=_folder/('body_sling_'+_name+'.py');_lines=_path.read_text().splitlines()
 _code='\n'.join(_lines[3:])
 if _name=='h':
  assert _code.count('x=-.15+.025')==1
  _code=_code.replace('x=-.15+.025','x=-.095+.010')
 exec(compile(_code,str(_path),'exec'))
