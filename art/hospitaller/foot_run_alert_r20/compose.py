"""Complete native RGB media, exact timing, and decoded Downloads readback."""
import sys
from pathlib import Path

mode=sys.argv[sys.argv.index('--mode')+1]
assert mode in ('Sprint','Alert')
del sys.argv[sys.argv.index('--mode'):sys.argv.index('--mode')+2]
source=Path(__file__).resolve().parent.parent/'combat_ready_slash_r17/compose_r17.py'
code=source.read_text()
for before,after in {'Sword + shield R17 | ':f'Sword + shield {mode.lower()} R20 | ',
    'Crusader_Combat_Ready_Slash_R17_':f'Crusader_Sword_Shield_{mode}_R20_'}.items():
    assert code.count(before)==1,before
    code=code.replace(before,after)
namespace=dict(__file__=str(source),__name__='r20_native_media')
exec(compile(code,str(source),'exec'),namespace)
namespace['main']()
