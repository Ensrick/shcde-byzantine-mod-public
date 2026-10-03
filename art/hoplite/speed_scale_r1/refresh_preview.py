"""Retain the separately installed audio R4 without changing the staged art."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
path=ROOT/'runtime/preview/out/spear_audio_r4/validation.json'
proof=json.loads(path.read_text());record=json.loads((ROOT/'runtime/preview/installed.json').read_text())
game=Path(record['game']);dll=game/'BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll'
assert proof['checks']=='ALL CHECKS PASSED' and sha(dll)==proof['candidateDllSha256']==record['runtimeDllSha256']
art=json.loads((HERE/'art_receipt.json').read_text())
for relative,h in art['before'].items():
    assert sha(game/'BepInEx/plugins/ByzantinePreview/units/Hoplite'/relative)==h
baseline=json.loads((HERE/'baseline.json').read_text())
baseline['prior_preview_dll_sha256']=baseline['installed_preview_dll_sha256']
baseline['installed_preview_dll_sha256']=sha(dll)
baseline['preview_update_receipt_sha256']=sha(path)
baseline['preview_sources']=proof['candidateSources']
baseline['preview_snapshot']=str(path.parent/'runtime_snapshot')
(HERE/'baseline.json').write_text(json.dumps(baseline,indent=2)+'\n')
print('Verified separate audio R4 installation; unchanged Hoplite art; preserve new Preview DLL')
