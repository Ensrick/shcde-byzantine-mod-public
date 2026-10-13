"""Committed, line-preserving excerpt of a decompile that coverage manifests cite.

The full decompile of an installed plugin lives in session scratch and disappears; the manifest's load-bearing
citations (why a range is unreachable, how banks are filled) must not. The excerpt keeps every cited line, with
a few lines of context, at its own line number; every other line is blank, so 'excerpt.cs:12408' is the
decompile's line 12408. A sidecar .json records the DLL and decompile hashes and the included lines.

    py -3 tools/art_coverage/make_excerpt.py --source <full decompile.cs> --manifest art/vanguard/COVERAGE.json \
        --out tools/art_coverage/evidence/ByzantineUnits-178aedb3.decompiled.excerpt.cs \
        --dll <game>/BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll --decompiler "ilspycmd 9.1.0.7988"
    py -3 tools/art_coverage/make_excerpt.py --check --out <excerpt.cs> --manifest art/vanguard/COVERAGE.json [--source <full.cs>]

--check verifies the excerpt against its sidecar, that every manifest citation of it lies on included lines and,
with --source, that every included line equals the full decompile. Exit 0 = OK, 1 = mismatch.
"""
import argparse, hashlib, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import coverage_gate as cg  # noqa: E402

SCHEMA = 'byz-decompile-excerpt/1'
PROSE_LINE = re.compile(r'(?<=[:,])(\d{4,5})(?:-(\d{4,5}))?')


def sha(b):
    return hashlib.sha256(b).hexdigest().upper()


def lf(b):
    """The excerpt is written LF-only and hashed LF-normalized, so a checkout with or without core.autocrlf
    (CRLF or LF working bytes) still matches its sidecar."""
    return b.replace(b'\r\n', b'\n')


def wanted_lines(manifests, excerpt_rel, max_line, context):
    """Lines cited (path:line) to the excerpt in each manifest, plus 4-5 digit line numbers named in its
    prose notes (they refer to the same decompile), each with context lines."""
    cited, prose = set(), set()
    for mp in manifests:
        raw = cg.load_json(Path(mp).read_bytes(), str(mp))
        for _where, ref in cg.all_refs(raw):
            parsed = cg.parse_ref(ref)
            if parsed and parsed[0].replace('\\', '/') == excerpt_rel:
                for a, b in parsed[1]:
                    cited.update(range(a, b + 1))

        def walk(v, k=''):
            if isinstance(v, dict):
                for kk, x in v.items():
                    walk(x, kk)
            elif isinstance(v, list):
                for x in v:
                    walk(x, k)
            elif isinstance(v, str) and (k.lower().endswith(('note', 'notes')) or k == 'gaps'):
                for a, b in PROSE_LINE.findall(v):
                    a, b = int(a), int(b or a)
                    if 1 <= a <= b <= max_line and b - a < 200:
                        prose.update(range(a, b + 1))
        walk(raw)
    keep = set()
    for n in cited | prose:
        keep.update(range(max(1, n - context), min(max_line, n + context) + 1))
    return cited, keep


def ranges_of(lines):
    out, start, prev = [], None, None
    for n in sorted(lines):
        if start is None:
            start = prev = n
        elif n == prev + 1:
            prev = n
        else:
            out.append([start, prev])
            start = prev = n
    if start is not None:
        out.append([start, prev])
    return out


def build(a):
    src = Path(a.source).read_bytes()
    lines = lf(src).decode('utf-8').split('\n')
    trailing = lines and lines[-1] == ''
    if trailing:
        lines.pop()
    out = Path(a.out)
    rel = out.resolve().relative_to(cg.REPO).as_posix()
    cited, keep = wanted_lines(a.manifest, rel, len(lines), a.context)
    text = '\n'.join(x if i + 1 in keep else '' for i, x in enumerate(lines)) + ('\n' if trailing else '')
    data = text.encode('utf-8')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    side = {'schema': SCHEMA,
            'excerpt': rel, 'excerptSha256': sha(data), 'lineEndings': 'LF; excerptSha256 is over LF-normalized bytes',
            'source': {'what': 'decompile of the installed ByzantineUnits.dll (full file not committed)',
                       'sha256': sha(src), 'lines': len(lines), 'decompiler': a.decompiler},
            'dll': {'path': '<game>/BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll',
                    'sha256': sha(Path(a.dll).read_bytes()) if a.dll else None},
            'context': a.context, 'citedLines': len(cited), 'includedRanges': ranges_of(keep),
            'manifests': [Path(m).resolve().relative_to(cg.REPO).as_posix() for m in a.manifest],
            'generatedBy': 'tools/art_coverage/make_excerpt.py',
            'note': 'Line N of the excerpt is line N of the decompile; lines outside includedRanges are blank on purpose.'}
    out.with_suffix('.json').write_bytes((json.dumps(side, indent=1) + '\n').encode('utf-8'))
    print(f'{rel}: {len(cited)} cited lines, {len(keep)} kept of {len(lines)}; sha256 {side["excerptSha256"][:16]}')
    return 0


def check(a):
    out = Path(a.out)
    data = lf(out.read_bytes())
    side = json.loads(out.with_suffix('.json').read_bytes())
    problems = []
    if sha(data) != side['excerptSha256']:
        problems.append('excerpt sha256 differs from its sidecar')
    lines = data.decode('utf-8').split('\n')
    if lines and lines[-1] == '':
        lines.pop()
    if len(lines) != side['source']['lines']:
        problems.append(f'excerpt has {len(lines)} lines, the source had {side["source"]["lines"]}')
    keep = {n for a_, b_ in side['includedRanges'] for n in range(a_, b_ + 1)}
    cited, _ = wanted_lines(a.manifest, side['excerpt'], len(lines), 0)
    missing = sorted(cited - keep)
    if missing:
        problems.append(f'manifest cites lines not in the excerpt: {missing[:20]}')
    if a.source:
        src = Path(a.source).read_bytes()
        if sha(src) != side['source']['sha256']:
            problems.append('--source is not the decompile the sidecar names')
        full = lf(src).decode('utf-8').split('\n')
        for i, x in enumerate(lines, start=1):
            if (x if i in keep else '') != (full[i - 1] if i in keep else '') or (i not in keep and x):
                problems.append(f'line {i} differs from the source')
                break
    for p in problems:
        print('EXCERPT CHECK FAILED: ' + p)
    if not problems:
        print(f'excerpt OK: {side["excerpt"]} ({len(keep)} lines kept, {len(cited)} cited)' +
              (' and equal to the full decompile' if a.source else ''))
    return 1 if problems else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--source')
    ap.add_argument('--manifest', action='append', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--dll')
    ap.add_argument('--decompiler', default=None)
    ap.add_argument('--context', type=int, default=3)
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args(argv)
    if a.check:
        return check(a)
    if not a.source:
        ap.error('--source is required to build')
    return build(a)


if __name__ == '__main__':
    sys.exit(main())
