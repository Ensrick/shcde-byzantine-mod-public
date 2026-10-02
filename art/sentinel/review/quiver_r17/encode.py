"""Reuse the inspected R16 Blender VSE encoder with this folder's frame list."""
from pathlib import Path
HERE = Path(__file__).resolve().parent
source = HERE.parent / 'shot_r16/encode.py'
exec(compile(source.read_text(), str(source), 'exec'), {'__file__': __file__, '__name__': '__main__'})
