"""Scoped exact recipes: independent saved contacts, real Cycles, full-cycle media."""
from pathlib import Path
import ast
H=Path(__file__).resolve().parent;P=H.parent
text=(P/'design_r82/check.py').read_text()
text=text[:text.index("for n,v in S['protected_actions'].items():")]+"for n,v in S['protected_actions_sha256'].items():\n assert __import__('hashlib').sha256(json.dumps(a.ac_sig(bpy.data.actions[n]),separators=(',',':')).encode()).hexdigest()==v,('saved original action changed',n)\n(H/'saved_preservation.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],meshes=len(S['protected_meshes']),materials=len(S['protected_materials']),actions=len(S['protected_actions_sha256']),protected=True),indent=2))\nprint('## saved actual target contact and original preservation pass',flush=True)\n"
ast.parse(text);(H/'check.py').write_text(text)
text=(P/'design_r82/render.py').read_text().replace('saved lance walk','saved saber walk').replace('Mameluke_R82_Slow_Walk_Lance','Mameluke_R83_Slow_Walk_Saber').replace('Fitted rear armor candidate: actual target contacts passed','Complete saber walk candidate: actual target contacts passed')
ast.parse(text);(H/'render.py').write_text(text)
text=(P/'design_r82/compose.py').read_text().replace('lance_r82','saber_r83').replace('Slow walk R82','Saber walk R83').replace('Full horse or lance cropped','Full horse or saber cropped').replace('fitted rear barding visual review pending','saber walking visual review pending')
ast.parse(text);(H/'compose.py').write_text(text)
print('R83 scoped media scripts AST parsed; original recipes unchanged')
