"""Record completed offline checks after a no-restore build, without repeating them."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
game=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
dll=game/'BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll'
saved=HERE/'out/runtime_check_repository/runtime/preview/bin/Release/net481/ByzantinePreview.dll'
assert sha(dll)==sha(saved),'Installed DLL changed during checks'
log=HERE/'runtime_checks.log';text=log.read_text()
assert text.rstrip().endswith('ALL CHECKS PASSED')
assets=HERE/'out/staged/units/Hoplite/assets.sha256'
assert 'runtime SHA256: '+sha(dll) in text and 'Hoplite assets SHA256: '+sha(assets) in text
result=dict(dllSha256=sha(dll),hopliteAssetsSha256=sha(assets),checks='ALL CHECKS PASSED',logSha256=sha(log),build='dotnet run --no-restore; current sources compiled with existing offline project assets')
(HERE/'runtime_validation.json').write_text(json.dumps(result,indent=2)+'\n')
print('Runtime and full-package checks recorded')
