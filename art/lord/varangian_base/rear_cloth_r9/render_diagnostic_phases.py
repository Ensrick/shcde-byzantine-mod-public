"""Five complete views at declared phases; diagnosis, not full-action approval."""
from pathlib import Path
import sys
base=Path(__file__).parent.parent;script=base/'render_motion_checkpoint_r19.py'
code=script.read_text();old="range(sc.frame_start,sc.frame_end+1,2 if '--step2' in sys.argv else 1)"
assert code.count(old)==1
code=code.replace(old,'[120,160,170,180,300]')
sys.argv=[sys.argv[0],'--all5',sys.argv[-1]];__file__=str(script)
exec(compile(code,str(script),'exec'),globals())
