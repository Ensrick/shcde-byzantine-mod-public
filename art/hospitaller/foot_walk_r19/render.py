"""Reuse the native matched-angle renderer without changing shared sources."""
from pathlib import Path

source=Path(__file__).resolve().parent.parent/'foot_walk_r18/render.py'
code=source.read_text()
namespace=dict(__file__=str(source),__name__='r19_native_renderer')
exec(compile(code,str(source),'exec'),namespace)
