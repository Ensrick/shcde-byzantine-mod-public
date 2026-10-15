"""Existing native RGB compositor with an explicit Icon transfer filename."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'foot_attacks_r27/media.py'
code=source.read_text()
before="f'overhead_{state}.gif'"
assert code.count(before)==1
code=code.replace(before,"f'icon_thrust_{state}.gif'")
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='r29_native_media'))
