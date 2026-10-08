"""Render and bake sequentially in one owned headless Blender process."""
from pathlib import Path
import runpy
H=Path(__file__).resolve().parent
runpy.run_path(str(H/'render.py'),run_name='__main__')
runpy.run_path(str(H/'bake.py'),run_name='__main__')
