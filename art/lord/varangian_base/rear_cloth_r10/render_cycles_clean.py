"""Clearer review transport only: original Cycles scene path, 16 samples + OIDN.

Does not save or modify the candidate's geometry, motion, materials or lights.
"""
from pathlib import Path

base = Path(__file__).with_name('render_cycles_action.py')
code = base.read_text()
assert code.count('rs.setup_render(cfg,8)') == 1
code = code.replace('rs.setup_render(cfg,8)', 'rs.setup_render(cfg,16)')
assert code.count('sc.render.film_transparent=False;') == 1
code = code.replace('sc.render.film_transparent=False;',
    "sc.cycles.use_denoising=True;sc.cycles.denoiser='OPENIMAGEDENOISE';sc.render.film_transparent=False;")
assert code.count('samples=8,threads=2') == 1
code = code.replace('samples=8,threads=2', "samples=16,denoiser='OPENIMAGEDENOISE',threads=2")
exec(compile(code, str(base), 'exec'), globals())
