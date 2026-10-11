"""Current native RGB, charcoal background and decoded paired R19 publication."""
from pathlib import Path

source=Path(__file__).resolve().parent.parent/'combat_ready_slash_r17/compose_r17.py'
code=source.read_text()
for before,after in {'Sword + shield R17 | ':'Sword + shield walk R19 | ',
    'Crusader_Combat_Ready_Slash_R17_':'Crusader_Sword_Shield_Walk_R19_revised_'}.items():
    assert code.count(before)==1,before
    code=code.replace(before,after)
namespace=dict(__file__=str(source),__name__='r19_native_media')
exec(compile(code,str(source),'exec'),namespace)
namespace['main']()
