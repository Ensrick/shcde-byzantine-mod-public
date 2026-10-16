"""Independent saved source/body/foot equality and original native guard fixtures."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from motion import SOURCE,SOURCE_SHA

source=Path(__file__).resolve().parent.parent/'body_thrust_r34/audit_protection.py'
code=source.read_text().replace('from straight import *','from straight import *\nSOURCE=Path('+repr(str(SOURCE))+')\nSOURCE_SHA='+repr(SOURCE_SHA))
before='np.arange(121,193.001,.25)'
assert code.count(before)==1
code=code.replace(before,"np.arange(build['start'],build['end']+.001,.25)")
before="if field=='location' and name==P+'Hips':"
assert code.count(before)==1
code=code.replace(before,"if field=='location' and name in {P+n for n in build['body_location_changes']}:")
before="allowed_translation_changes=[P+'Hips']"
assert code.count(before)==1
code=code.replace(before,"allowed_translation_changes=[P+n for n in build['body_location_changes']]")
before='    dump(a.out,result)'
assert code.count(before)==1
code=code.replace(before,before+"\n    assert result['foot_support_passed'],result")
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
