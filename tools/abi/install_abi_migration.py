"""Install AbiMigrate outputs into the game with guards, backup, receipts and rollback.

Incident 2026-10-08 (docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md). Usage:

    py -3 tools/abi/install_abi_migration.py --game <game dir> --bundle <dir> [--dry-run]

<bundle> holds, per plugin, <Name>.dll (the AbiMigrate output) and <Name>.receipt.json (its
receipt), and optionally new-files.json listing whole new files to add (for example the ByzantineSdk
plugin the retargeted plugins bind to): [{"target": "BepInEx/plugins/...", "source": "<file in bundle>",
"sha256": "...", "sourceCommit": "..."}]. Existing targets require the exact SHA-256 in
"replaces". Without that hash, the target must be absent. Before anything is written the installer requires: the game closed; no other installer
running; tools/abi committed with no local edits; each installed DLL still byte-identical to the
receipt's input; each migrated DLL identical to the receipt's output; a fresh AbiMigrateVerify PASS
and AbiCheck PASS for every migrated DLL. It then copies each current DLL to
BepInEx/plugins_archive/abi-migration-<stamp>/ (outside plugin scanning; nothing is deleted),
replaces it, re-hashes everything, requires every other plugin and config file unchanged, runs
AbiCheck over the whole plugin set, and writes runtime/abi/receipts/<stamp>.json.
Rollback: py -3 tools/abi/rollback_abi_migration.py --receipt runtime/abi/receipts/<stamp>.json
"""
import argparse, datetime, hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TOOLS = REPO / 'tools' / 'abi'
sys.path.insert(0, str(REPO / 'tools' / 'game_install'))
import install_lock  # noqa: E402  (one writer at a time + journal; incident 2026-10-08)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', **kw)


def pwsh(script):
    p = run(['pwsh', '-NoProfile', '-NonInteractive', '-Command', script])
    if p.returncode != 0:
        raise SystemExit('PowerShell query failed: ' + p.stderr.strip())
    return p.stdout.strip()


def game_closed():
    names = pwsh("@(Get-Process | Where-Object { $_.ProcessName -match '(?i)^(SHCDE|Stronghold.*Crusader)' } | "
                 "Select-Object -ExpandProperty ProcessName) -join ','")
    if names:
        raise SystemExit('REFUSED: the game is running (' + names + '). Nothing was changed; no process was touched.')


def no_other_installer():
    """Backstop for installers that do not take the install lock yet: refuse while any other process
    runs an install/rollback script. Our own ancestors (the shell or test that launched us, the SE
    updater calling us for its dependent bundle) are excluded, so wrappers never block themselves."""
    raw = pwsh(r"@(Get-CimInstance Win32_Process | ForEach-Object { [pscustomobject]@{ Id = $_.ProcessId; Parent = $_.ParentProcessId; Name = $_.Name; Cmd = $_.CommandLine } }) | ConvertTo-Json -Compress -Depth 2")
    rows = json.loads(raw) if raw else []
    if isinstance(rows, dict):
        rows = [rows]
    parent = {int(r['Id']): int(r['Parent'] or 0) for r in rows}
    ancestors, pid = set(), os.getpid()
    while pid and pid not in ancestors:
        ancestors.add(pid)
        pid = parent.get(pid, 0)
    pattern = re.compile(r'(?i)(install|rollback)[^\\/\s"]*\.(py|ps1)')
    def executable_text(row):
        cmd = row['Cmd']
        if ((row.get('Name') or '').lower() in ('pwsh.exe', 'powershell.exe')
                and not re.search(r'(?i)\b(?:Invoke-Expression|iex)\b|\[scriptblock\]\s*::\s*create', cmd)):
            # A single-quoted PowerShell here-string is literal data, frequently
            # a Python render-plan script mentioning an installer filename. It
            # cannot execute that filename. Do not suppress expandable double-
            # quoted here-strings (they can execute $()), unterminated strings,
            # commands outside the literal, explicit dynamic evaluation, or actual
            # child installer processes. This remains a heuristic backstop; the
            # atomic shared lock and protected inventory are separate guards.
            cmd = re.sub(r"(?ms)@'\r?\n.*?^[ \t]*'@(?=[\s;|&\"])", '', cmd)
        return cmd
    others = [' '.join((r['Cmd'] or '').split())[:200] for r in rows
              if int(r['Id']) not in ancestors and r['Cmd'] and pattern.search(executable_text(r))
              and 'Get-CimInstance' not in r['Cmd']]
    if others:
        raise SystemExit('REFUSED: another installer appears to be running:\n  ' + '\n  '.join(others))


def tools_commit():
    dirty = run(['git', '-C', str(REPO), 'status', '--porcelain', '--', 'tools/abi']).stdout.strip()
    if dirty:
        raise SystemExit('REFUSED: tools/abi has uncommitted changes; install only from committed tools:\n' + dirty)
    return run(['git', '-C', str(REPO), 'log', '-1', '--format=%H', '--', 'tools/abi']).stdout.strip()


def built(tool):
    # Always build (incremental): the binary must come from the committed sources checked above.
    dll = TOOLS / tool / 'bin' / 'Release' / 'net9.0' / (tool + '.dll')
    p = run(['dotnet', 'build', str(TOOLS / tool / (tool + '.csproj')), '-c', 'Release', '-nologo', '-v', 'q'])
    if p.returncode != 0 or not dll.exists():
        raise SystemExit('build failed for ' + tool + ':\n' + p.stdout[-2000:])
    return dll


def broken_set(abicheck, game, report):
    """Names of installed assemblies AbiCheck reports BROKEN (whole install, native check included)."""
    run(['dotnet', str(abicheck), '--game', str(game), '--native', '--quiet', '--json', str(report)])
    data = json.loads(Path(report).read_text(encoding='utf-8'))
    return {p['Path'] for p in data['Plugins'] if p['Status'] in ('BROKEN', 'ERROR')}


def inventory(game, skip):
    out = {}
    for rel in ('BepInEx/plugins', 'BepInEx/config', 'BepInEx/patchers', 'BepInEx/tools'):
        root = game / rel
        for p in root.rglob('*'):
            if p.is_file():
                r = p.relative_to(game).as_posix()
                if r not in skip:
                    out[r] = sha(p)
    return out


def validate_expected_targets(path, game, items, new_files):
    with Path(path).open('rb') as stream:
        raw = stream.read(16777217)
    if len(raw) > 16777216:
        raise SystemExit('REFUSED: expected targets exceed 16 MiB')
    expected = json.loads(raw)
    if Path(expected['Game']).resolve() != game:
        raise SystemExit('REFUSED: expected target game differs')
    admitted = [(str(Path(r['Target']).resolve()).casefold(), r['Before'] or '', r['Candidate']) for r in expected['Rows']]
    actual = [(str(i['target'].resolve()).casefold(), i['receipt']['input']['sha256'].upper(), i['receipt']['output']['sha256'].upper()) for i in items]
    actual += [(str(f['target'].resolve()).casefold(), (f['row'].get('replaces') or '').upper(), f['row']['sha256'].upper()) for f in new_files]
    if len({r[0] for r in admitted}) != len(admitted) or sorted(actual) != sorted(admitted):
        raise SystemExit('REFUSED: dependent target domain changed after outer snapshot')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', required=True)
    ap.add_argument('--bundle', required=True)
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--expected-targets', help='Outer updater exact pre-snapshotted target domain')
    # Tests (tools/abi/test_compat_gate.ps1) redirect receipts away from the repository.
    ap.add_argument('--receipt-dir', default=os.environ.get('ABI_RECEIPT_DIR'))
    a = ap.parse_args()
    game, bundle = Path(a.game).resolve(), Path(a.bundle).resolve()
    plugins = game / 'BepInEx' / 'plugins'
    commit = tools_commit()
    game_closed(); no_other_installer()
    abicheck, verifier = built('AbiCheck'), built('AbiMigrateVerify')

    new_files = []
    nf = bundle / 'new-files.json'
    if nf.exists():
        for row in json.loads(nf.read_text(encoding='utf-8')):
            src_file, target = bundle / row['source'], game / row['target']
            if not target.resolve().is_relative_to(plugins):
                raise SystemExit('REFUSED: new file outside BepInEx/plugins: ' + row['target'])
            if sha(src_file) != row['sha256'].upper():
                raise SystemExit('REFUSED: ' + row['source'] + ' does not match new-files.json')
            expected = row.get('replaces')
            if expected:
                if not target.is_file() or sha(target) != expected.upper():
                    raise SystemExit('REFUSED: ' + row['target'] + ' does not match the expected file SHA-256 in "replaces".')
            elif target.exists():
                raise SystemExit('REFUSED: ' + row['target'] + ' exists and new-files.json does not name its current '
                                 'SHA-256 in "replaces" (upgrades must state exactly what they replace).')
            new_files.append({'source': src_file, 'target': target, 'row': row})
    env = [x for f in new_files if f['target'].suffix.lower() == '.dll' for x in ('--env', str(f['source']))]

    items = []
    for rec_path in sorted(bundle.glob('*.receipt.json')):
        rec = json.loads(rec_path.read_text(encoding='utf-8'))
        migrated = bundle / (rec_path.name[:-len('.receipt.json')] + '.dll')
        src = Path(rec['input']['path'])
        # The target is the installed plugin file the migration was made from.
        target = src if src.resolve().is_relative_to(plugins) else None
        if target is None:
            raise SystemExit(f'REFUSED: {rec_path.name}: input {src} is not an installed plugin file')
        if sha(target) != rec['input']['sha256'].upper():
            raise SystemExit(f'REFUSED: {target} changed since it was migrated (now {sha(target)[:16]}); re-run AbiMigrate.')
        if sha(migrated) != rec['output']['sha256'].upper():
            raise SystemExit(f'REFUSED: {migrated} does not match its receipt output hash.')
        v = run(['dotnet', str(verifier), str(target), str(migrated), str(game)] + [str(f['source'].parent) for f in new_files[:1]])
        if v.returncode != 0:
            raise SystemExit(f'REFUSED: AbiMigrateVerify failed for {migrated.name}:\n{v.stdout[-3000:]}')
        c = run(['dotnet', str(abicheck), '--game', str(game), '--plugin', str(migrated), '--quiet',
                 '--se-dir', str(plugins / '000shcdese')] + env)
        if c.returncode != 0:
            raise SystemExit(f'REFUSED: AbiCheck failed for {migrated.name}:\n{c.stdout[-3000:]}')
        items.append({'target': target, 'migrated': migrated, 'receipt': rec, 'receiptFile': rec_path,
                      'verifier': v.stdout.strip().splitlines()[-1], 'abicheck': c.stdout.strip().splitlines()[-1]})
    for f in new_files:
        if f['target'].suffix.lower() == '.dll':
            c = run(['dotnet', str(abicheck), '--game', str(game), '--plugin', str(f['source']), '--quiet'] + env)
            if c.returncode != 0:
                raise SystemExit('REFUSED: AbiCheck failed for new file ' + f['source'].name + ':\n' + c.stdout[-3000:])
            f['abicheck'] = c.stdout.strip().splitlines()[-1]
    if not items and not new_files:
        raise SystemExit('REFUSED: no *.receipt.json or new-files.json in ' + str(bundle))

    if a.expected_targets:
        validate_expected_targets(a.expected_targets, game, items, new_files)

    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    backup = game / 'BepInEx' / 'plugins_archive' / ('abi-migration-' + stamp)
    plan = [{'target': i['target'].relative_to(game).as_posix(), 'from': i['receipt']['input']['sha256'],
             'to': i['receipt']['output']['sha256'], 'version': i['receipt']['pluginVersion']} for i in items]
    plan += [{'target': f['target'].relative_to(game).as_posix(), 'from': f['row'].get('replaces') or None, 'to': f['row']['sha256'],
              'version': {'before': None, 'after': f['row'].get('version')}} for f in new_files]
    print(json.dumps({'backup': str(backup), 'toolsCommit': commit, 'plan': plan}, indent=2))
    if a.dry_run:
        print('DRY RUN: every precondition passed; nothing was written.')
        return

    token = install_lock.acquire(str(game), 'install_abi_migration ' + stamp, 'install ' + ', '.join(p['target'] for p in plan))
    if token is None:
        raise SystemExit('REFUSED: another session holds the game install lock (see above). Nothing was changed.')
    primary = None
    try:
        install(a, game, items, new_files, plan, stamp, backup, commit, abicheck, token)
    except BaseException as error:
        primary = error
        raise
    finally:
        try:
            if not install_lock.release(str(game), token):
                raise RuntimeError('install-lock release refused')
        except Exception as cleanup:
            if primary is not None:
                print('Install-lock release also failed: ' + str(cleanup), file=sys.stderr)
            else:
                raise SystemExit('Install committed but lock release failed: ' + str(cleanup))


def install(a, game, items, new_files, plan, stamp, backup, commit, abicheck, token=None, receipt_adapter=None):
    # A package caller may adapt only the receipt payload; publication and rollback
    # remain owned by this transaction. Existing callers retain the original schema.
    plugins = game / 'BepInEx' / 'plugins'
    skip = {i['target'].relative_to(game).as_posix() for i in items} | {f['target'].relative_to(game).as_posix() for f in new_files}
    backup.mkdir(parents=True, exist_ok=False)
    broken_before = broken_set(abicheck, game, backup / 'abicheck-before.json')
    before = inventory(game, skip)
    game_closed(); no_other_installer()
    # Recheck all owned targets under the lock, before the first write.
    for f in new_files:
        expected = f['row'].get('replaces')
        if expected:
            if not f['target'].exists() or sha(f['target']) != expected.upper():
                raise SystemExit('REFUSED: upgrade target changed before write: ' + f['row']['target'])
        elif f['target'].exists():
            raise SystemExit('REFUSED: new target appeared before write: ' + f['row']['target'])
    for i in items:
        if sha(i['target']) != i['receipt']['input']['sha256'].upper():
            raise SystemExit('REFUSED: migrated target changed before write: ' + str(i['target']))
    def require_owned_lock():
        if token is not None:
            held = install_lock.read_lock(install_lock.paths(str(game))[0])
            if held is None or held.get('token') != token.removeprefix('nested:'):
                raise RuntimeError('install-lock ownership changed; preserve current files and backup')
    require_owned_lock()
    done, added, owned_temps, owned_receipts = [], [], [], []
    try:
        for f in new_files:
            require_owned_lock()
            f['target'].parent.mkdir(parents=True, exist_ok=True)
            if f['target'].exists():   # an upgrade named by "replaces": keep the old file in the backup
                old = backup / f['target'].relative_to(game)
                old.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f['target'], old)
                if sha(old) != f['row']['replaces'].upper():
                    raise RuntimeError('upgrade backup hash mismatch: ' + f['row']['target'])
                f['replaced'] = True
            tmp = f['target'].with_name(f['target'].name + '.abi-new')
            with tmp.open('xb') as output:
                owned_temps.append(tmp)
                with f['source'].open('rb') as source:
                    shutil.copyfileobj(source, output)
                output.flush()
                os.fsync(output.fileno())
            shutil.copystat(f['source'], tmp)
            if sha(tmp) != f['row']['sha256'].upper():
                raise RuntimeError('candidate temporary copy differs')
            added.append(f)  # Track before a replace that may complete then raise.
            os.replace(tmp, f['target'])
            if sha(f['target']) != f['row']['sha256'].upper():
                raise RuntimeError('installed hash mismatch for new file ' + f['row']['target'])
        for i in items:
            require_owned_lock()
            rel = i['target'].relative_to(game)
            dest = backup / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(i['target'], dest)
            if sha(dest) != i['receipt']['input']['sha256'].upper():
                raise RuntimeError('backup copy mismatch for ' + str(rel))
            tmp = i['target'].with_name(i['target'].name + '.abi-new')
            with tmp.open('xb') as output:
                owned_temps.append(tmp)
                with i['migrated'].open('rb') as source:
                    shutil.copyfileobj(source, output)
                output.flush()
                os.fsync(output.fileno())
            shutil.copystat(i['migrated'], tmp)
            if sha(tmp) != i['receipt']['output']['sha256'].upper():
                raise RuntimeError('migration temporary copy differs')
            done.append(i)  # Track before a replace that may complete then raise.
            os.replace(tmp, i['target'])
            if sha(i['target']) != i['receipt']['output']['sha256'].upper():
                raise RuntimeError('installed hash mismatch for ' + str(rel))
        after = inventory(game, skip)
        if after != before:
            changed = sorted(set(k for k in before.keys() | after.keys() if before.get(k) != after.get(k)))
            raise RuntimeError('other plugin/config files changed during installation: ' + ', '.join(changed[:20]))
        newly_broken = broken_set(abicheck, game, backup / 'abicheck-after.json') - broken_before
        if newly_broken:
            raise RuntimeError('this install makes AbiCheck report newly BROKEN assemblies: ' + ', '.join(sorted(newly_broken)))
        full = run(['dotnet', str(abicheck), '--game', str(game), '--native', '--quiet'])
        if full.returncode != 0:
            raise RuntimeError('final whole-install native ABI failed: ' + full.stdout[-2000:])
        receipt = {
            'schema': 'byzantine_abi_migration_install/1',
            'installedAt': datetime.datetime.now().astimezone().isoformat(),
            'toolsCommit': commit,
            'game': str(game),
            'seVersion': items[0]['receipt']['targetSe']['version'] if items else None,
            'seSha256': items[0]['receipt']['targetSe']['sha256'] if items else sha(plugins / '000shcdese' / 'SHCDESE.dll'),
            'backup': backup.relative_to(game).as_posix(),
            'items': [{'target': i['target'].relative_to(game).as_posix(), 'pluginGuid': i['receipt']['pluginGuid'],
                       'version': i['receipt']['pluginVersion'], 'inputSha256': i['receipt']['input']['sha256'],
                       'installedSha256': i['receipt']['output']['sha256'], 'ruleCounts': i['receipt']['ruleCounts'],
                       'retargetedTypes': i['receipt'].get('retargetedTypes', []), 'addedDependency': i['receipt'].get('addedDependency'),
                       'verifier': i['verifier'], 'abicheck': i['abicheck']} for i in items],
            'newFiles': [{'target': f['target'].relative_to(game).as_posix(), 'sha256': f['row']['sha256'].upper(),
                          'inputSha256': f['row'].get('replaces'),
                          'sourceCommit': f['row'].get('sourceCommit'), 'version': f['row'].get('version'),
                          'abicheck': f.get('abicheck')} for f in new_files],
            'otherFilesPreserved': len(before),
            'abicheckAfterExit': full.returncode,
            'abicheckAfter': full.stdout.strip().splitlines()[-1] if full.stdout.strip() else '',
            'gameStarted': False,
            'liveAcceptance': 'pending: agent must verify actual silent graphics/batch launch before author visual/feel review; no launch by this installer',
        }
        out = (Path(a.receipt_dir) if a.receipt_dir else REPO / 'runtime' / 'abi' / 'receipts') / (stamp + '.json')
        out.parent.mkdir(parents=True, exist_ok=True)
        published_receipt = receipt_adapter(receipt) if receipt_adapter is not None else receipt
        text = json.dumps(published_receipt, indent=2) + '\n'
        for receipt_path in (out, backup / 'receipt.json'):
            # Exclusive creation never overwrites a foreign or earlier receipt.
            with receipt_path.open('x', encoding='utf-8', newline='\n') as stream:
                st = os.fstat(stream.fileno())
                owned_receipts.append((receipt_path, st.st_dev, st.st_ino, text.encode('utf-8')))
                stream.write(text)
                stream.flush()
                os.fsync(stream.fileno())
        for i in items:
            shutil.copy2(i['receiptFile'], backup / i['receiptFile'].name)
        install_lock.journal(str(game), {'session': 'install_abi_migration ' + stamp, 'action': 'change',
                                         'summary': 'installed ' + ', '.join(f"{p['target']} {p['version']['after']}" for p in plan),
                                         'receipt': str(out), 'abicheck': receipt['abicheckAfter']})
        print('INSTALLED ' + ', '.join(f"{p['target']} {p['version']['after']}" for p in plan))
        print('AbiCheck over the whole plugin set: ' + receipt['abicheckAfter'])
        shown = out.relative_to(REPO).as_posix() if out.is_relative_to(REPO) else str(out)
        print('Receipt: ' + shown)
        if receipt_adapter is None:
            print('Rollback: py -3 tools/abi/rollback_abi_migration.py --receipt ' + shown)
        elif published_receipt.get('rollback'):
            print('Rollback: ' + published_receipt['rollback'])
        return published_receipt
    except Exception as e:
        try:
            require_owned_lock()
            try:
                game_closed()
            except BaseException as blocked:
                raise SystemExit('FAILED; recovery blocked: ' + str(blocked) + '; original: ' + str(e))
            for i in done:
                if i['target'].exists() and (not i['target'].is_file() or sha(i['target']) not in (i['receipt']['output']['sha256'].upper(), i['receipt']['input']['sha256'].upper())):
                    raise SystemExit('FAILED; foreign migrated target preserved; recovery required: ' + str(e))
            for f in added:
                if f['target'].exists() and (not f['target'].is_file() or sha(f['target']) not in (f['row']['sha256'].upper(), (f['row'].get('replaces') or '').upper())):
                    raise SystemExit('FAILED; foreign added target preserved; recovery required: ' + str(e))
            for i in done:
                if sha(backup / i['target'].relative_to(game)) != i['receipt']['input']['sha256'].upper():
                    raise SystemExit('FAILED; migration backup changed; original: ' + str(e))
            for f in added:
                if f.get('replaced') and sha(backup / f['target'].relative_to(game)) != f['row']['replaces'].upper():
                    raise SystemExit('FAILED; upgrade backup changed; original: ' + str(e))
            for temp in owned_temps:
                if temp.exists():
                    kept = backup / 'failed-temporaries' / temp.relative_to(game)
                    kept.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(temp), str(kept))
            for i in reversed(done):
                if i['target'].is_file() and sha(i['target']) == i['receipt']['input']['sha256'].upper():
                    continue
                shutil.copy2(backup / i['target'].relative_to(game), i['target'])
            for f in reversed(added):
                if f['target'].is_file() and sha(f['target']) == (f['row'].get('replaces') or '').upper():
                    continue
                dest = backup / 'failed-new-files' / f['target'].relative_to(game)
                dest.parent.mkdir(parents=True, exist_ok=True)
                if f['target'].exists():
                    shutil.move(str(f['target']), str(dest))
                if f.get('replaced'):
                    shutil.copy2(backup / f['target'].relative_to(game), f['target'])
            for i in done:
                if sha(i['target']) != i['receipt']['input']['sha256'].upper():
                    raise SystemExit('FAILED; restored migration differs; original: ' + str(e))
            for f in added:
                original = f['row'].get('replaces')
                if original:
                    if not f['target'].is_file() or sha(f['target']) != original.upper():
                        raise SystemExit('FAILED; restored upgrade differs; original: ' + str(e))
                elif f['target'].exists():
                    raise SystemExit('FAILED; new target remained; original: ' + str(e))
            for index, (path, device, inode, expected) in enumerate(owned_receipts):
                if not path.exists():
                    continue
                st = path.lstat()
                if (st.st_dev, st.st_ino) != (device, inode) or not expected.startswith(path.read_bytes()):
                    raise SystemExit('FAILED; foreign receipt preserved; recovery required: ' + str(path))
                revoked = backup / 'revoked-receipts' / (str(index) + '-' + path.name)
                revoked.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(path), str(revoked))
        except BaseException as recovery:
            raise SystemExit('FAILED original: ' + str(e) + '; recovery incomplete: ' + str(recovery))
        raise SystemExit(f'FAILED and restored {len(done)} replaced file(s), moved {len(added)} new file(s) aside: {e}')


if __name__ == '__main__':
    main()
