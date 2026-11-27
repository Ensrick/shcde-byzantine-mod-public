"""List installed files that pin the exact SHA-256 of a plugin DLL a bundle is about to replace.

Read-only. Run it for every DLL a bundle replaces, before staging: each hit is a dependent that will refuse the new
build (for example ByzantineCataphractTest's art*/units.sha256 pin on ByzantineUnits) and needs its own
requalification in the same bundle.

    py -3 tools/abi/find_dependency_pins.py --game "<game folder>" \
        --dll BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll --dll BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll

Searches BepInEx/ (archives, caches, logs and media skipped) for the hash as lower/upper hex in ASCII and UTF-16 and
as raw bytes. A plugin that binds another by reflection without a hash pin is not reported: that still needs a
contract check (see runtime/cataphract-test/units-binding-0.1.77.1 for an example).
"""
import argparse
import hashlib
import pathlib
import sys

SKIP_DIRS = {'plugins_archive', 'cache'}
SKIP_SUFFIXES = {'.dds', '.png', '.wav', '.ogg', '.log', '.bak'}
MAX_BYTES = 64 << 20


def patterns(digest):
    text = digest.lower()
    return [text.encode(), text.upper().encode(), text.encode('utf-16-le'), text.upper().encode('utf-16-le'),
            bytes.fromhex(text)]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--game', required=True)
    parser.add_argument('--dll', action='append', required=True, help='game-relative path of a DLL being replaced')
    args = parser.parse_args(argv)
    game = pathlib.Path(args.game)
    pins = {}
    for relative in args.dll:
        path = game / relative
        if not path.is_file():
            sys.exit(f'missing {relative}')
        pins[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
        print(f'{relative} {pins[relative]}')
    hits = 0
    for path in sorted((game / 'BepInEx').rglob('*')):
        parts = set(path.relative_to(game).parts)
        if not path.is_file() or parts & SKIP_DIRS or path.suffix.lower() in SKIP_SUFFIXES:
            continue
        if path.stat().st_size > MAX_BYTES:
            continue
        try:
            data = path.read_bytes()
        except OSError as error:
            print(f'unreadable {path.relative_to(game)}: {error}')
            continue
        for relative, digest in pins.items():
            if any(p in data for p in patterns(digest)):
                hits += 1
                print(f'PIN {path.relative_to(game).as_posix()} pins {relative}')
    print(f'{hits} pin(s) found' if hits else 'no installed file pins these DLL hashes')
    return 0


if __name__ == '__main__':
    sys.exit(main())
