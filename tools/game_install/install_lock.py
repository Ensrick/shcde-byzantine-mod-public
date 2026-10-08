"""One writer at a time for the shared game install, and a journal of every change made to it.

Why (incident 2026-10-08, docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md): about a dozen sessions
share ONE live game install. In 76 minutes two of them made three changes to it (ByzantineUnits
0.1.55, 0.1.56, then the Script Extender) without any of the others, or the author, being told. The
lock serializes writers; the journal is the place every session and the author can read "what changed
in the game, by whom, when, and did AbiCheck pass".

    py -3 tools/game_install/install_lock.py acquire --game <dir> --session "<who>" --purpose "<what>" [--minutes 30]
        -> prints a token; exit 3 if another session holds an unexpired lock (its holder is printed)
    py -3 tools/game_install/install_lock.py release --game <dir> --token <token>
    py -3 tools/game_install/install_lock.py record  --game <dir> --session "<who>" --summary "<text>" [--receipt <path>] [--abicheck "<PASS/FAIL line>"]
    py -3 tools/game_install/install_lock.py status  --game <dir> [--tail 20]

Files (outside BepInEx/plugins and patchers, so nothing scans them): BepInEx/byzantine-install.lock and
BepInEx/byzantine-install-journal.jsonl (append-only). An expired lock is reported, never silently
taken: pass --break-stale only after checking the holder is gone, and it is journaled.
"""
import argparse, datetime, json, os, secrets, socket, sys
from pathlib import Path


def paths(game):
    root = Path(game) / 'BepInEx'
    if not root.is_dir():
        raise SystemExit('not a game folder with BepInEx: ' + str(game))
    return root / 'byzantine-install.lock', root / 'byzantine-install-journal.jsonl'


def now():
    return datetime.datetime.now().astimezone()


def journal(game, entry):
    _, j = paths(game)
    entry = {'at': now().isoformat(timespec='seconds'), **entry}
    with open(j, 'a', encoding='utf-8') as f:
        f.write(json.dumps(entry, ensure_ascii=False) + '\n')


def read_lock(lock):
    try:
        return json.loads(lock.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return None
    except Exception as e:
        return {'unreadable': str(e)}


def acquire(game, session, purpose, minutes=30, break_stale=False):
    lock, _ = paths(game)
    held = read_lock(lock)
    inherited = os.environ.get('BYZANTINE_INSTALL_LOCK_TOKEN')
    if held is not None and inherited and held.get('token') == inherited:
        # Nested step of the holder's own transaction (for example the SE updater installing its
        # dependent bundle): proceed under the outer lock; the outer step releases it.
        journal(game, {'session': session, 'action': 'nested', 'purpose': purpose, 'under': held.get('session')})
        return 'nested:' + inherited
    if held is not None:
        expired = 'expires' in held and datetime.datetime.fromisoformat(held['expires']) < now()
        if not expired or not break_stale:
            state = 'EXPIRED (check the holder is gone, then --break-stale)' if expired else 'held'
            print(f"LOCKED ({state}) by {held.get('session')} since {held.get('since')}: {held.get('purpose')}", file=sys.stderr)
            return None
        journal(game, {'session': session, 'action': 'break-stale-lock', 'previous': held})
        os.replace(lock, lock.with_name(lock.name + '.stale-' + now().strftime('%Y%m%d-%H%M%S')))
    token = secrets.token_hex(8)
    data = {'session': session, 'purpose': purpose, 'token': token, 'pid': os.getpid(), 'host': socket.gethostname(),
            'since': now().isoformat(timespec='seconds'), 'expires': (now() + datetime.timedelta(minutes=minutes)).isoformat(timespec='seconds')}
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)   # atomic: exactly one creator wins
    except FileExistsError:
        held = read_lock(lock)
        print(f"LOCKED by {held.get('session') if held else '?'} (lost the race)", file=sys.stderr)
        return None
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1)
    journal(game, {'session': session, 'action': 'acquire', 'purpose': purpose})
    return token


def release(game, token):
    if token.startswith('nested:'):
        return True
    lock, _ = paths(game)
    held = read_lock(lock)
    if held is None:
        return True
    if held.get('token') != token:
        print(f"REFUSED: lock belongs to {held.get('session')}", file=sys.stderr)
        return False
    released = lock.with_name(lock.name + '.released')
    os.replace(lock, released)          # keep the last lock record readable; replaced by the next release
    journal(game, {'session': held.get('session'), 'action': 'release', 'purpose': held.get('purpose')})
    return True


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('acquire'); a.add_argument('--game', required=True); a.add_argument('--session', required=True)
    a.add_argument('--purpose', required=True); a.add_argument('--minutes', type=int, default=30); a.add_argument('--break-stale', action='store_true')
    r = sub.add_parser('release'); r.add_argument('--game', required=True); r.add_argument('--token', required=True)
    c = sub.add_parser('record'); c.add_argument('--game', required=True); c.add_argument('--session', required=True)
    c.add_argument('--summary', required=True); c.add_argument('--receipt'); c.add_argument('--abicheck')
    s = sub.add_parser('status'); s.add_argument('--game', required=True); s.add_argument('--tail', type=int, default=20)
    o = ap.parse_args()
    if o.cmd == 'acquire':
        t = acquire(o.game, o.session, o.purpose, o.minutes, o.break_stale)
        if t is None:
            sys.exit(3)
        print(t)
    elif o.cmd == 'release':
        sys.exit(0 if release(o.game, o.token) else 4)
    elif o.cmd == 'record':
        journal(o.game, {'session': o.session, 'action': 'change', 'summary': o.summary, 'receipt': o.receipt, 'abicheck': o.abicheck})
    else:
        lock, j = paths(o.game)
        held = read_lock(lock)
        print('lock: ' + (json.dumps({k: v for k, v in held.items() if k != 'token'}) if held else 'free'))
        if j.exists():
            for line in j.read_text(encoding='utf-8').splitlines()[-o.tail:]:
                print(line)


if __name__ == '__main__':
    main()
