"""Read/copy existing session evidence. No launch/input; raw log remains local."""
import argparse, datetime, hashlib, json, re, shutil
from pathlib import Path

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--game', required=True); ap.add_argument('--out', required=True); a = ap.parse_args()
    game = Path(a.game); out = Path(a.out); out.mkdir(parents=True, exist_ok=False)
    files = []
    for relative in ('BepInEx/LogOutput.log', 'BepInEx/plugins/StrongholdStaticPreview/StrongholdStaticPreview.dll', 'BepInEx/config/StrongholdStaticPreview.cfg', 'BepInEx/plugins/ByzantineSdk/ByzantineSdk.dll', 'BepInEx/plugins/000shcdese/SHCDESE.dll'):
        source = game / relative; before = sha(source); copy = out / source.name; shutil.copy2(source, copy)
        files.append({'path': relative, 'sha256': before, 'copySHA256': sha(copy), 'stable': before == sha(source) == sha(copy)})
    raw = (out / 'LogOutput.log').read_text(encoding='utf-8', errors='replace')
    loaded = re.findall(r'Loading \[Static building preview ([^\]]+)\]', raw)
    stages = re.findall(r'GARRISON_CLICK schema=1 stage=([a-z-]+)', raw)
    result = {'schema': 'garrison_click_capture/1', 'collectedAt': datetime.datetime.now().astimezone().isoformat(), 'files': files, 'loadedGarrisonVersions': loaded, 'clickStages': stages, 'cursorStarts': len(re.findall(r'Garrison cursor start:', raw)), 'committedMapClicks': len(re.findall(r'Garrison map click:', raw)), 'interpretation': 'Diagnostic click stages missing: handler reachability is UNKNOWN.' if not stages else 'Click handler reached; inspect the final gate and existing mapper/placement diagnostics.', 'authorAcceptance': 'pending', 'gameStartedOrControlled': False}
    (out / 'evidence.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'files'}, indent=2))
    if not all(f['stable'] for f in files): raise RuntimeError('Capture changed while copying; preserve it and take another capture')
if __name__ == '__main__': main()
