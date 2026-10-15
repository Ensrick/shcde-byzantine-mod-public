"""Record the actual Icon sword as well as the complete original rig motion."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'foot_byzantine_attacks_r28/inventory.py'
code=source.read_text()
before="if any(word in o.name.lower() for word in ('weapon', 'shield', 'sword'))"
assert code.count(before)==1
code=code.replace(before,"if o.name=='IB_Spathion' or any(word in o.name.lower() for word in ('weapon', 'shield', 'sword'))")
namespace=dict(__file__=str(source),__name__='r29_icon_inventory')
exec(compile(code,str(source),'exec'),namespace)
namespace['main']()
