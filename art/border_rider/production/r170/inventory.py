"""Read approved sources/stage metadata and live dependencies; never install/render.

Frozen scene bytes are checked in chunks, not copied. Historical stage receipts
are inventoried, not recertified as a complete pixel/semantic export.
"""
import hashlib
import json
from pathlib import Path
import sys
from datetime import datetime, timezone

O = Path(__file__).resolve().parent
R = O.parents[3]
G = Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def main():
    frozen = json.loads((O.parent/'r164/inputs.json').read_bytes())
    sources = []
    stages = []
    for action in frozen['actions']:
        name = action['id']
        path = R/action['candidate']
        actual = sha(path)
        sources.append(dict(action=name, path=action['candidate'], bytes=path.stat().st_size,
                            sha256=actual, expected_sha256=action['candidate_sha256'],
                            matches=actual == action['candidate_sha256']))
        record = dict(action=name, expected_pairs=action['samples']*8)
        for stage, leaf in [('raw', 'frames.json'), ('finished', 'receipt.json'), ('atlas', 'atlas_receipt.json'), ('semantic', 'receipt.json')]:
            folder = O.parent/'r164/_work'/stage/name
            # Receipt filenames vary by stage/version. Report their names; do
            # not infer validity from existence or adopt old partial pilots.
            record[stage] = [p.name for p in folder.glob('*.json')] if folder.is_dir() else []
            if stage == 'raw' and (folder/leaf).is_file():
                receipt = json.loads((folder/leaf).read_bytes())
                record['raw_declared_pairs'] = len(receipt.get('frames', []))
                record['raw_declared_complete'] = receipt.get('complete')
        stages.append(record)
    live = []
    for owner in ['ByzantinePreview', 'ByzantineUnits', 'ByzantineTeamHeraldry', 'ByzantineMountedHybrid', 'ByzantineBorderRiderActions', '000shcdese']:
        path = G/'BepInEx/plugins'/owner/('SHCDESE.dll' if owner == '000shcdese' else owner+'.dll')
        live.append(dict(owner=owner, installed=path.is_file(),
                         sha256=sha(path) if path.is_file() else None))
    sys.path.insert(0, str(R/'runtime/cataphract-fast-export-20261102'))
    from owned_run_native import Native
    memory = Native().sample()
    result = dict(schema='border-rider-r170-delivery-inventory/1',
                  recorded_utc=datetime.now(timezone.utc).isoformat(), sources=sources,
                  all_29_sources_verified=len(sources) == 29 and all(s['matches'] for s in sources),
                  stages=stages, historical_receipts_recertified=False,
                  installed=live, memory=memory, game_writes=False, rendered=False,
                  complete_variant_bank=False, ready_for_author_game_test=False)
    dest=O/'evidence';dest.mkdir(exist_ok=True)
    (dest/'inventory.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
    print(json.dumps(dict(verified_sources=sum(s['matches'] for s in sources),
                          declared_full_raw=sum(s.get('raw_declared_pairs') == s['expected_pairs'] and s.get('raw_declared_complete') for s in stages),
                          installed_border_action_addon=live[4]['installed'],
                          available_physical_GiB=round(memory['availablePhysical']/2**30, 2),
                          available_commit_GiB=round(memory['systemAvailableCommit']/2**30, 2))))
    if not result['all_29_sources_verified']:
        raise SystemExit('Frozen scene verification failed')


if __name__ == '__main__':
    main()
