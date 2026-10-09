"""Widen the original game review camera to keep the airborne lance in frame."""
from pathlib import Path
H=Path(__file__).resolve().parent
t=(H/'render.py').read_text(encoding='utf-8')
t=t.replace("for view,direction in views.items():", "for view,direction in views.items():\n        if view!='game':continue")
t=t.replace("6.9 if view=='game' else 8.5", "8.5")
t=t.replace("'game':6.9", "'game':8.5")
exec(compile(t,str(H/'render.py'),'exec'))
