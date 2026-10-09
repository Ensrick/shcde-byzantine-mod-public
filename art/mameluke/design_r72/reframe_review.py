"""Re-render only the clipped side views; no native scene or action changes."""
from pathlib import Path
H=Path(__file__).resolve().parent
t=(H/'render.py').read_text(encoding='utf-8')
t=t.replace("for view,direction in views.items():", "for view,direction in views.items():\n        if view=='game':continue")
exec(compile(t,str(H/'render.py'),'exec'))
