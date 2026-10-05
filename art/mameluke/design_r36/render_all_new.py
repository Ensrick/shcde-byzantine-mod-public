"""One headless renderer, R35 red pair then R36 brass/charcoal pairs."""
from pathlib import Path
H=Path(__file__).resolve().parent
for script in (H.parent/'design_r35/render.py',H/'render.py'):
 exec(compile(script.read_text(),str(script),'exec'),{'__file__':str(script),'__name__':'__main__'})
print('## all six new armor variants rendered',flush=True)
