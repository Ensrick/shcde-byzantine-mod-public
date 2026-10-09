"""Owned whitespace and syntax check only; never normalizes shared Markdown."""
import ast
from pathlib import Path
H=Path(__file__).resolve().parent
for p in H.glob('*.md'):p.write_bytes(p.read_bytes().rstrip(b'\r\n')+b'\n')
files=list(H.glob('*.py'))
for p in files:ast.parse(p.read_text(encoding='utf-8'),filename=str(p))
print('Owned Python syntax checked:',len(files))
