"""Preserve existing session evidence without launching the game or sending input."""
import argparse, hashlib, json, shutil
from datetime import datetime, timezone
from pathlib import Path

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(); p.add_argument('--game',required=True);p.add_argument('--out',required=True); a=p.parse_args()
    game=Path(a.game).resolve(); out=Path(a.out).resolve(); out.mkdir(parents=True,exist_ok=False)
    paths=['BepInEx/LogOutput.log','BepInEx/plugins/ByzantineSdk/ByzantineSdk.dll','BepInEx/plugins/StrongholdStaticPreview/StrongholdStaticPreview.dll','BepInEx/plugins/000shcdese/SHCDESE.dll','Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll']
    rows=[]
    for rel in paths:
        original=game/rel; saved=out/rel; saved.parent.mkdir(parents=True,exist_ok=True); before=sha(original); shutil.copy2(original,saved)
        rows.append({'path':rel,'sha256':sha(saved),'bytes':saved.stat().st_size,'stable':before==sha(saved)==sha(original)})
    text=(out/paths[0]).read_text(errors='replace')
    selected=[line for line in text.splitlines() if any(mark in line for mark in ('GARRISON_CLICK','GARRISON_MAPPER','Garrison cursor','Garrison native mapper','Garrison map click','Loading [Byzantine SDK','Loading [Static building preview'))]
    report={'capturedAtUTC':datetime.now(timezone.utc).isoformat(),'files':rows,'stable':all(r['stable'] for r in rows),'stages':selected}
    (out/'capture.json').write_text(json.dumps(report,indent=2)+'\n'); print('\n'.join(selected))
    if not report['stable']: raise RuntimeError('Session evidence changed during capture; retain and collect fresh')
if __name__=='__main__':main()
