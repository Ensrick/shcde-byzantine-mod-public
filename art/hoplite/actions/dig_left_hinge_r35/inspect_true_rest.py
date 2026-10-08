"""Reopen with the prospective source-only LEFT bind-hinge correction."""
from pathlib import Path
import sys
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
source=(H/'inspect_saved_pose.py').read_text(encoding='utf-8')
source=source.replace('import guard_upper_body as g','import guard_upper_body as g\nfrom guard_left_bind_hinge import LeftBindHingeGuard')
source=source.replace('guard=g.NativeGuard(rig,K)','guard=LeftBindHingeGuard(rig,K)')
source=source.replace("'guard':audit,", "'source_hinge_guard_script':g._receipt(H/'guard_left_bind_hinge.py'),'underlying_inspector_script':g._receipt(H/'inspect_saved_pose.py'),'guard':audit,")
exec(compile(source,str(Path(__file__)),'exec'))
