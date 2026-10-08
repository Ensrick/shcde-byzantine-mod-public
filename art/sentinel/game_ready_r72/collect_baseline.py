"""Preserve exact current installed bytes and an existing log without game input."""
import argparse,hashlib,json,shutil,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--game',type=Path,required=True);ap.add_argument('--root',type=Path,required=True)
    args=ap.parse_args();dest=args.root/'installed_baseline';dest.mkdir(exist_ok=True)
    rows=[]
    for source,name in [(REPO/'runtime/units/installed.json','installed.json'),
        (args.game/'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll','ByzantineUnits.dll'),
        (args.game/'BepInEx/plugins/ByzantineUnits/info.json','info.json'),
        (args.game/'BepInEx/plugins/ByzantineUnits/units/Sentinel/body_archer/manifest.json','manifest.json'),
        (args.game/'BepInEx/LogOutput.log','LogOutput.log')]:
        before=source.stat();hash_before=sha(source);out=dest/name
        assert not out.exists(),'Preserve an existing collection; do not overwrite'
        shutil.copy2(source,out);after=source.stat();hash_after=sha(source)
        rows.append(dict(file=name,sha256=sha(out),bytes=out.stat().st_size,source_hash_before=hash_before,
            source_hash_after=hash_after,source_mtime_before=before.st_mtime,source_mtime_after=after.st_mtime,
            changed_during_collection=hash_before!=hash_after or before.st_mtime!=after.st_mtime))
    assert not any(r['changed_during_collection'] for r in rows),'Unstable collection'
    record=dict(collected_at=time.strftime('%Y-%m-%dT%H:%M:%S%z'),files=rows,game_started=False,
        version=json.loads((dest/'installed.json').read_text())['version'],scope='Current installed runtime and unchanged R70 Sentinel atlas before approved R72 installation; existing log only.',
        log_session_boundary='Existing log may predate latest runtime install. No new game session was started; existing log does not prove behavior of the latest installed runtime.')
    (dest/'evidence.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record))
if __name__=='__main__':main()
