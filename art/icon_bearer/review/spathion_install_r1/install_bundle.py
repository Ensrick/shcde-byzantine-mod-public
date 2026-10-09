"""One guarded transaction for the three spathion banks and version-only controller.

Install from committed FINAL.json; no desktop/game launch, no dependency swap.
Snapshots and rollback live on the game's drive. Shared owner receipt changes
are semantic owned JSON object replacements through the tested private-index
receipt helper, not a whole shared-file rewrite.
"""
import argparse
import copy
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO / 'tools/game_install'))
import install_lock

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()

def execute(cmd, log=None):
    p = subprocess.run([str(s) for s in cmd], cwd=REPO, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if log:
        Path(log).write_text(p.stdout + p.stderr, encoding='utf-8')
    if p.returncode:
        raise RuntimeError(f'Command failed ({p.returncode}): {cmd[0]} {p.stdout[-1200:]} {p.stderr[-1200:]}')
    return p.stdout

def closed():
    execute(['pwsh', '-NoProfile', '-File', HERE / 'assert_closed.ps1'])

def snapshot(game):
    return {p.relative_to(game).as_posix(): sha(p) for root in ('BepInEx/plugins', 'BepInEx/config')
            for p in (game / root).rglob('*') if p.is_file()}

def object_span(text, wanted):
    decoder = json.JSONDecoder(); found = []
    for i, c in enumerate(text):
        if c != '{':
            continue
        try:
            value, size = decoder.raw_decode(text[i:])
        except ValueError:
            continue
        if value == wanted:
            found.append((i, i + size))
    assert len(found) == 1, 'Owned receipt object not unique'
    return found[0]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', required=True, type=Path)
    ap.add_argument('--bundle', required=True, type=Path)
    ap.add_argument('--controller', required=True, type=Path)
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args(); game = args.game.resolve(); bundle = args.bundle.resolve()
    stamp = datetime.datetime.now().astimezone().strftime('%Y%m%d-%H%M%S')
    commit = execute(['git', 'rev-parse', 'HEAD']).strip()
    frozen_path = HERE / 'FINAL.json'
    frozen = json.loads(frozen_path.read_text())
    # The release's committed proof, scripts and source inputs must be the bytes inspected.
    for rel in frozen['committedInputs']:
        actual = (REPO / rel).read_bytes()
        committed = subprocess.check_output(['git', 'show', commit + ':' + rel], cwd=REPO)
        if Path(rel).suffix == '.blend':
            assert actual == committed, rel
        else:
            assert actual.replace(b'\r\n', b'\n') == committed.replace(b'\r\n', b'\n'), rel
    assert sha(args.controller) == frozen['controllerSha256']
    controller_root = 'BepInEx/plugins/ByzantineIconBearerController'
    owner_root = 'BepInEx/plugins/ByzantineUnits'
    roots = {
        'IconBearer': owner_root + '/units/IconBearer/body_bedouin_healer',
        'IconBearerAttacks': controller_root + '/attacks',
        'IconBearerVictory': controller_root + '/victory',
    }
    writes = {}
    for unit, target in roots.items():
        atlas = bundle / unit / 'body_bedouin_healer'
        man = json.loads((atlas / 'manifest.json').read_text())
        assert man['unit'] == unit and man['teamMaskStrength'] == 1.0
        names = ['manifest.json', 'frames.tsv'] + [n for p in man['pages'] for n in (p['name'], p['mask'])]
        for name in names:
            assert Path(name).name == name
            src = atlas / name
            assert sha(src) == frozen['banks'][unit]['files'][name], (unit, name)
            writes[target + '/' + name] = src
        sources = atlas.parent / 'sources.json'
        assert sha(sources) == frozen['banks'][unit]['sourcesSha256']
        for rel, digest in frozen['renderInputs'].items():
            assert sha(REPO / rel) == digest.upper(), rel
        if unit != 'IconBearer':
            writes[target + '/sources.json'] = sources
        previous = game / target / 'frames.tsv'
        previous_manifest=json.loads((previous.parent/'manifest.json').read_text())
        previous_names={'manifest.json','frames.tsv'} | {n for page in previous_manifest['pages'] for n in (page['name'],page['mask'])}
        if unit != 'IconBearer':previous_names.add('sources.json')
        assert {p.name for p in previous.parent.iterdir()} == previous_names, ('Unexpected file in owned bank',unit)
        def slots(path):
            return {tuple(line.split('\t')[:2]) for line in path.read_text().splitlines()[1:]}
        assert slots(previous) == slots(atlas / 'frames.tsv'), ('Slot coverage changed', unit)
    writes[controller_root + '/ByzantineIconBearerController.dll'] = args.controller.resolve()
    writes[controller_root + '/info.json'] = REPO / 'runtime/icon-bearer/info.json'
    backup = REPO / 'runtime/icon-bearer/backups' / (stamp + '-spathion')
    assert backup.resolve().is_relative_to(REPO.resolve()) and backup.drive.lower() == game.drive.lower()
    backup.mkdir(parents=True)
    session = 'Sol Icon Bearer spathion ' + stamp
    closed()
    token = install_lock.acquire(str(game), session, 'Icon Bearer0.1.7 spathion art; identical gameplay', minutes=30)
    if token is None:
        raise RuntimeError('Another installer owns the shared game lock')
    moved, replaced, promoted = [], [], False
    try:
        closed()
        execute(['pwsh', '-NoProfile', '-File', REPO / 'runtime/icon-bearer/checks/check_dependency_stack.ps1',
                 '-GamePath', game, '-OutputPath', backup / 'dependencies.json'], backup / 'dependencies.log')
        execute(['pwsh', '-NoProfile', '-File', HERE / 'verify_compiled_identity.ps1', '-GamePath', game,
                 '-Baseline', game / controller_root / 'ByzantineIconBearerController.dll', '-Candidate', args.controller,
                 '-OutputPath', backup / 'compiled_identity.json'], backup / 'compiled_identity.log')
        execute(['pwsh', '-NoProfile', '-File', REPO / 'runtime/icon-bearer/checks/check_game_dependencies.ps1',
                 '-GamePath', game, '-AssemblyPath', args.controller], backup / 'game_dependencies.log')
        abi = ['dotnet', REPO / 'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll', '--game', game, '--native']
        execute(abi, backup / 'abi_before.log')
        before = snapshot(game)
        owner_receipt = REPO / 'runtime/units/installed.json'
        controller_receipt = REPO / 'runtime/icon-bearer/installed.json'
        owner_text = owner_receipt.read_text(encoding='utf-8')
        owner = json.loads(owner_text); controller = json.loads(controller_receipt.read_text())
        owner_sha, controller_sha = sha(owner_receipt), sha(controller_receipt)
        assert controller['version'] == '0.1.6'
        for entry in controller['files']:
            assert sha(game / controller_root / entry['name']) == entry['sha256'], entry['name']
        old_entries = [e for e in owner['files'] if e['path'].replace('\\', '/').startswith('units/IconBearer/body_bedouin_healer/')]
        for entry in old_entries:
            assert sha(game / owner_root / entry['path']) == entry['sha256'], entry['path']
        (backup / 'owner_receipt_before.json').write_text(owner_text, encoding='utf-8')
        shutil.copy2(controller_receipt, backup / 'controller_receipt_before.json')
        (backup / 'before.json').write_text(json.dumps(before, indent=2))
        for unit, target in roots.items():
            stage = backup / ('stage_' + unit); stage.mkdir()
            for rel, source in writes.items():
                if rel.startswith(target + '/'):
                    shutil.copy2(source, stage / Path(rel).name)
                    assert sha(stage / Path(rel).name) == sha(source)
        if args.dry_run:
            print('DRY RUN PASS: three banks, slots, sources, compiled identity, dependency stack and ABI; game unchanged.')
            return
        assert sha(owner_receipt) == owner_sha and sha(controller_receipt) == controller_sha, 'Receipt changed during preflight'
        assert snapshot(game) == before, 'Game files changed during preflight'
        closed()
        install_lock.journal(str(game), dict(session=session, action='write-begin', sourceCommit=commit, paths=sorted(writes)))
        for unit, target in roots.items():
            destination = game / target
            assert destination.resolve().is_relative_to(game) and destination.is_dir()
            saved = backup / ('previous_' + unit)
            os.replace(destination, saved); moved.append((destination, saved))
            os.replace(backup / ('stage_' + unit), destination)
        for name in ('ByzantineIconBearerController.dll', 'info.json'):
            rel = controller_root + '/' + name; dest = game / rel
            shutil.copy2(dest, backup / name); replaced.append((dest, backup / name))
            shutil.copy2(writes[rel], dest)
        after = snapshot(game)
        assert all(after.get(p) == sha(src) for p, src in writes.items()), 'Installed byte readback failed'
        owned = lambda p: p in writes or any(p.startswith(r + '/') for r in roots.values())
        assert {p:h for p,h in before.items() if not owned(p)} == {p:h for p,h in after.items() if not owned(p)}, 'Unrelated game/plugin/config bytes changed'
        abi_after = execute(abi, backup / 'abi_after.log')
        assert sha(owner_receipt) == owner_sha and sha(controller_receipt) == controller_sha, 'Receipt changed during write'
        relative_backup = backup.relative_to(REPO).as_posix()
        verification = dict(state='INSTALLED', version='0.1.7', sourceCommit=commit, backup=relative_backup,
            changedFiles=sum(before.get(p) != h for p,h in after.items()), writtenFiles=len(writes),
            protectedFiles=len([p for p in before if not owned(p)]), configsUnchanged=True,
            controller='All108 compiled methods preserved; only version metadata/startup label changes',
            atlasFrames={u:frozen['banks'][u]['frames'] for u in roots},
            compiledIdentity=json.loads((backup/'compiled_identity.json').read_text()),
            abi=abi_after.strip().splitlines()[-1], liveAcceptance='pending; author tests; game not launched')
        proof = HERE / 'INSTALL_VERIFICATION.json'; proof.write_text(json.dumps(verification, indent=2)+'\n')
        new_entries = [dict(path=e.relative_to(game / owner_root).as_posix().replace('/', '\\'), sha256=after[e.relative_to(game).as_posix()], bytes=e.stat().st_size)
                       for e in sorted((game / roots['IconBearer']).iterdir()) if e.is_file()]
        spans = [object_span(owner_text, e) for e in old_entries]
        first, last = min(a for a,b in spans), max(b for a,b in spans)
        # Owner's atlas entries must be one contiguous section of files, never sweep other units.
        section = json.loads('[' + owner_text[first:last] + ']')
        assert section == old_entries
        replacement = ',\n    '.join(json.dumps(e, indent=2, ensure_ascii=False).replace('\n','\n    ') for e in new_entries)
        old_summary = next(u for u in owner['units'] if u['unit'] == 'IconBearer')
        new_summary = dict(old_summary, fromSource='art/icon_bearer/review/spathion_install_r1/FINAL.json', files=len(new_entries),
                           megabytes=round(sum(e['bytes'] for e in new_entries)/1048576,1))
        # Remove the stale absolute source pointer for this owned unit only.
        new_summary.pop('from', None)
        a,b = object_span(owner_text, old_summary)
        new_metadata = dict(version='0.1.7', sourceCommit=commit, receipt=proof.relative_to(REPO).as_posix(), backup=relative_backup)
        schema_anchor='"schema": "byzantine_units_installed/1",'
        updated=copy.deepcopy(controller)
        updated.update(version='0.1.7',state='INSTALLED',sourceCommit=commit,installed=datetime.datetime.now().astimezone().isoformat(),
                       backup=relative_backup, ownerDllSha256=sha(game / owner_root / 'ByzantineUnits.dll'),
                       dependencyStack=json.loads((backup/'dependencies.json').read_text()), spathion=verification,
                       files=[dict(name=p.removeprefix(controller_root+'/'),sha256=after[p]) for p in sorted(writes) if p.startswith(controller_root+'/')],
                       others=dict(count=verification['protectedFiles'],unchanged=True),liveAcceptance='pending')
        staged_receipt=backup/'controller_receipt_after.json'
        staged_receipt.write_text(json.dumps(updated,indent=2)+'\n',encoding='utf-8')
        parts=backup/'owned_receipt_parts.json'
        parts.write_text(json.dumps(dict(entries=new_entries,summary=new_summary,metadata=new_metadata,controller=str(staged_receipt))))
        execute([sys.executable,HERE/'commit_receipts.py',parts],backup/'receipt_commit.log')
        promoted = True
        install_lock.journal(str(game),dict(session=session,action='change',summary='INSTALLED Icon Bearer0.1.7 approved R3 spathion in all3 banks; identical compiled gameplay',
            receipt=proof.relative_to(REPO).as_posix(),abicheck=verification['abi']))
        print('INSTALLED0.1.7:',verification['abi'],'; game not launched; author visual QA pending.')
    except Exception:
        if promoted:
            # The installed bytes and committed receipts already agree and ABI passed.
            # A later journal I/O failure must not silently revert only the game.
            raise RuntimeError('Installation and receipts are promoted; final journal failed. Preserve validated installation and inspect backup logs.')
        for dest,saved in reversed(replaced):
            shutil.copy2(saved,dest)
        for dest,saved in reversed(moved):
            if dest.exists():
                os.replace(dest,backup/('failed_'+dest.parent.name+'_'+dest.name))
            os.replace(saved,dest)
        if moved or replaced:
            execute(['dotnet',REPO/'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll','--game',game,'--native'],backup/'abi_rollback.log')
            install_lock.journal(str(game),dict(session=session,action='rollback',receipt=relative_backup if 'relative_backup' in locals() else backup.relative_to(REPO).as_posix()))
            if (HERE/'INSTALL_VERIFICATION.json').exists():
                os.replace(HERE/'INSTALL_VERIFICATION.json',backup/'failed_verification.json')
        raise
    finally:
        install_lock.release(str(game),token)

if __name__ == '__main__':
    main()
