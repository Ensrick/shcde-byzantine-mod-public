"""Actual saved native closed-fist grip; fixed lighting and material shading."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent/'render.py'
code=p.read_text().replace("HERE=R8_FILE.parent","HERE=R8_FILE.parent/'aligned'")
code=code.replace("HERE/'manifest.json'", "HERE/('manifest_probe.json' if MODE=='probe' else 'manifest.json')")
exec(compile(code,str(p),'exec'))
