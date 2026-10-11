"""Scoped paired walk publication via the verified native-tint compositor."""
from pathlib import Path

source=Path(__file__).resolve().parent.parent/'combat_ready_slash_r17/compose_r17.py'
code=source.read_text()
for before,after in {
    'Sword + shield R17 | ': 'Sword + shield walk R18 | ',
    'Crusader_Combat_Ready_Slash_R17_': 'Crusader_Sword_Shield_Walk_R18_',
}.items():
    assert code.count(before)==1,before
    code=code.replace(before,after)
namespace=dict(__file__=str(source),__name__='r18_native_compositor')
exec(compile(code,str(source),'exec'),namespace)
namespace['main']()
