"""Use the existing checked native bake writer for this 180-frame action."""
from pathlib import Path
import re
H=Path(__file__).resolve().parent;R=H.parents[3]
source=R/'art/cataphract/review/soft_melee_cape_r58/save_scene.py'
code=source.read_text(encoding='utf-8')
code=re.sub(r'\b73\b','181',code);code=re.sub(r'\b72\b','180',code);code=re.sub(r'\b71\b','179',code)
code=code.replace('R58','R73').replace('Protected R55b attack, original grips/modes, original plume cache','Source-guided complete mounted cheer; original grips/modes; fresh cape and plume physics')
namespace={'__file__':str(source)};exec(compile(code,str(source),'exec'),namespace)
save=namespace['save']
