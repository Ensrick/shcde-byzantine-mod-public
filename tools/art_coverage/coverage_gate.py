"""Art coverage gate (V-15): which art does every reachable slot of every bank actually draw?

    py -3 tools/art_coverage/coverage_gate.py --manifest art/vanguard/COVERAGE.json --game <game>
        [--bundle <install bundle dir>] --out <report.json> [--render <COVERAGE.md>]
    py -3 tools/art_coverage/coverage_gate.py --fingerprint <page.png>     (pixel fingerprint of a legacy page)

Read-only. It never writes into the game folder (--out/--render inside --game are refused).

What it does (tools/art_coverage/README.md has the full description):
  * Builds the file view the loader will see under the manifest's installRoot: the installed tree, or
    with --bundle the installed tree overlaid with exactly what tools/abi/install_abi_migration.py
    would write (new-files.json rows and *.receipt.json migrated DLLs; case-insensitive paths). A target
    spelled through a Win32 alias of the root (8.3 short name, trailing dot or space, stream, junction)
    is refused.
  * Loads the base bank and every overlay bank with the installed loader's own rules (decompile of
    ByzantineUnits 178aedb3: Json.Parse, AtlasManifest.Parse/ReadVerified, FrameTable.Parse), refusing
    anything the loader would reject (and, where Python is stricter, some things it would accept).
  * Resolves every slot of every bank for a normal and an alternate request the way the installed
    loader and draw hook do: overlay null slots are filled from the base bank, then
    Alternate[s] ?? Normal[s].
  * Classifies each resolved frame by the BYTES of the page it lives on AND the range it serves:
    'current' when one 'current' provenance source registers both the colour page and its mask and
    declares that it supplies this range (for this bank); 'legacy' when the colour page is registered
    legacy or carries a registered legacy pixel fingerprint; 'stock' when the slot resolves to no
    Byzantine frame; otherwise 'unknown'.
  * Applies permanent waivers and interim author acceptances, each only to its exact ranges, banks
    and classes. 'unknown' is never waivable (fail closed).
  * Checks every citation; load-bearing ones (reach evidence of unrequired ranges, loader evidence,
    provenance, approvals of supplied ranges, waiver and acceptance quotes) must resolve, and a quote
    must be found at its cited lines, or the gate refuses.

First output line: the notice listing every action still legacy or stock (or 'COVERAGE: complete').
Exit codes: 0 PASS (nothing un-waived, or everything left is under an interim acceptance),
            2 RED, 3 REFUSED (invalid manifest, unresolvable load-bearing citation, wrong bank set,
            anything the loader would reject, unreadable files, internal error).
"""
import argparse, datetime, hashlib, json, math, os, posixpath, re, struct, subprocess, sys, zlib
from collections import Counter
from pathlib import Path

SCHEMA = 'byz-art-coverage/1'
REPORT_SCHEMA = 'byz-art-coverage-report/1'
REGISTRY_SCHEMA = 'byz-art-coverage-registry/1'
ATLAS_SCHEMA = 'byzantine_preview_assets/1'
FINGERPRINT_SCHEME = 'png-ihdr-idat-sha256/1'
FRAMES_HEADER = 'slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu'
EXIT_PASS, EXIT_RED, EXIT_REFUSED = 0, 2, 3
REPO = Path(__file__).resolve().parents[2]
GATE_DIR = 'tools/art_coverage'
REACH = ('native', 'private', 'private-relaxed', 'native-unassigned', 'private-unassigned', 'unknown')
ALWAYS_REQUIRED = ('native', 'private', 'unknown')
CLASSES = ('current', 'legacy', 'stock', 'unknown')
ORDER = {c: i for i, c in enumerate(CLASSES)}
COVERABLE = ('legacy', 'stock')          # 'unknown' (uncertified bytes) can never be waived or accepted
FILL_MODES = ('base-into-null-overlay-slots', 'none')
REF = re.compile(r'^\S.*:\d+(?:-\d+)?(?:,\d+(?:-\d+)?)*\Z')
REF_PARTS = re.compile(r'^(.*):(\d+)(?:-(\d+))?((?:,\d+(?:-\d+)?)*)\Z')
DATE = re.compile(r'^[0-9]{4}-[0-9]{2}-[0-9]{2}\Z')
HEX64 = re.compile(r'^[0-9A-Fa-f]{64}\Z')
HEX26 = re.compile(r'^[0-9A-Fa-f]{26}\Z')
# .NET number parsing (int.TryParse NumberStyles.Integer, float.TryParse NumberStyles.Float, Invariant):
# ASCII digits only; leading/trailing white space is exactly U+0009-U+000D and U+0020.
NET_WHITE = '\t\n\x0b\x0c\r '
INT_TEXT = re.compile(r'^[\t\n\x0b\x0c\r ]*[+-]?[0-9]+[\t\n\x0b\x0c\r ]*\Z')
FLOAT_TEXT = re.compile(r'^[\t\n\x0b\x0c\r ]*[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?[\t\n\x0b\x0c\r ]*\Z')
NET_NUMBER = re.compile(r'^[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z')
INT32_MIN, INT32_MAX = -2 ** 31, 2 ** 31 - 1
SINGLE_LIMIT = 3.4028234e38                # just under float.MaxValue: both .NET parsers read it the same
MIN_PPU = 1e-30                            # far above the single-precision underflow, far below any real ppu
PREFIX_BYTES = 1 << 18                     # pixel fingerprint pre-filter: first 256 KiB of scanlines
QUOTE_FOLD = {ord(c): '"' for c in '\'"\u2018\u2019\u201c\u201d'}
REF_KEYS = ('ref', 'refs', 'evidence', 'reachEvidence', 'supportingEvidence')


class GateError(Exception):
    """A refusal: the gate cannot certify the input (exit 3)."""


# ----------------------------------------------------------------------------- small helpers

def _no_dupes(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise GateError(f'duplicate JSON key {k!r}')
        out[k] = v
    return out


def _no_constant(name):
    raise GateError(f'non-finite number {name} (the loader and JSON reject it)')


def load_json(data, label, strict_utf8=False):
    """Parse JSON bytes; duplicate keys and NaN/Infinity are refusals (a reader could pick either value)."""
    try:
        text = data.decode('utf-8' if strict_utf8 else 'utf-8-sig')
        return json.loads(text, object_pairs_hook=_no_dupes, parse_constant=_no_constant)
    except GateError as e:
        raise GateError(f'{label}: {e}') from None
    except (UnicodeDecodeError, ValueError, RecursionError) as e:
        raise GateError(f'{label}: not valid JSON ({e})') from None


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest().upper()


def text_sha(data):
    """SHA-256 of a repo TEXT file (manifest, receipt, registry) over LF-normalized bytes, the git blob form,
    so the hash does not depend on core.autocrlf in the checkout. Game files and pages are hashed raw."""
    return sha_bytes(data.replace(b'\r\n', b'\n'))


class Hasher:
    """SHA-256 of files, cached for ONE evaluation only (files may change between installer phases)."""

    def __init__(self):
        self.cache = {}

    def file(self, path):
        k = os.path.normcase(os.path.abspath(str(path)))
        if k not in self.cache:
            h = hashlib.sha256()
            with open(path, 'rb') as f:
                for chunk in iter(lambda: f.read(1 << 20), b''):
                    h.update(chunk)
            self.cache[k] = h.hexdigest().upper()
        return self.cache[k]


def norm_rel(p):
    """A relative path in canonical posix form ('a/b/c'); absolute or escaping paths are refused."""
    s = str(p).replace('\\', '/')
    if not s or s.startswith('/') or re.match(r'^[A-Za-z]:', s):
        raise GateError(f'path must be relative: {p}')
    s = posixpath.normpath(s)
    if s in ('.', '..') or s.startswith('../'):
        raise GateError(f'path escapes its root: {p}')
    return s


def key(p):
    """Case-insensitive key of a relative path (Windows paths are case-insensitive)."""
    return norm_rel(p).lower()


def under(root_key, rel_key):
    """True when rel_key is strictly inside root_key (path-segment boundary, not a string prefix)."""
    return rel_key.startswith(root_key + '/')


def _is_ref(v):
    return isinstance(v, str) and REF.match(v.strip()) is not None


def _refs(v):
    """A citation field: one 'path:line' string or a list of them."""
    return [v] if isinstance(v, str) else list(v) if isinstance(v, list) else []


def _int(d, k, label):
    v = d.get(k) if isinstance(d, dict) else None
    if not isinstance(v, int) or isinstance(v, bool):
        raise GateError(f'{label}: "{k}" must be an integer')
    return v


def _need(d, k, label, types=None):
    if not isinstance(d, dict) or k not in d:
        raise GateError(f'{label}: missing "{k}"')
    v = d[k]
    if types is not None and (not isinstance(v, types) or (isinstance(v, bool) and bool not in _tuple(types))):
        raise GateError(f'{label}: "{k}" has the wrong type')
    return v


def _tuple(t):
    return t if isinstance(t, tuple) else (t,)


def resolve_path(repo, p, game=None, base=None):
    """Manifest paths: '<game>/...' is under the game folder, './...' under the manifest's folder,
    other relative paths are repo-relative."""
    s = str(p)
    if s.startswith('<game>/'):
        if game is None:
            raise GateError(f'{p}: <game> path without a game folder')
        return Path(game) / s[len('<game>/'):]
    if s.startswith('./') and base is not None:
        return Path(base) / s[2:]
    q = Path(s)
    return q if q.is_absolute() else Path(repo) / q


def _bank_set(banks, lab, bank_names):
    if banks == '*':
        return None
    if isinstance(banks, list) and banks and all(isinstance(b, str) for b in banks):
        bad = [b for b in banks if b.lower() not in bank_names]
        if bad:
            raise GateError(f'{lab}: unknown bank(s) {bad}')
        return {b.lower() for b in banks}
    raise GateError(f'{lab}: banks must be "*" or a non-empty list of bank names')


# ----------------------------------------------------------------------------- citations

def parse_ref(ref):
    """'path:12', 'path:12-14', 'path:3,7-9' -> (path, [(first, last), ...]) or None."""
    m = REF_PARTS.match(str(ref).strip())
    if not m:
        return None
    segs = [(int(m.group(2)), int(m.group(3) or m.group(2)))]
    segs += [(int(a), int(b or a)) for a, b in re.findall(r'(\d+)(?:-(\d+))?', m.group(4) or '')]
    return m.group(1), segs


def ref_location(path):
    """Where a cited path lives: ('git', rev, path) for 'git:<rev>:<path>' (a committed version),
    ('game', rel), ('manifest', rel) for './', ('home', rel) for '~/' (local context, never load-bearing),
    ('absolute', path) (refused) or ('repo', rel)."""
    s = str(path)
    if s.startswith('git:'):
        rev, sep, rel = s[4:].partition(':')
        return ('git', rev, rel) if sep and rev and rel else ('invalid', s)
    if s.startswith('<game>/'):
        return ('game', s[len('<game>/'):])
    if s.startswith(('~/', '~\\')):
        return ('home', s[2:])
    if s.startswith('./'):
        return ('manifest', s[2:])
    if re.match(r'^[A-Za-z]:', s) or s.startswith(('/', '\\')):
        return ('absolute', s)
    return ('repo', s)


def _split_lines(data):
    lines = data.decode('utf-8', errors='replace').split('\n')
    if lines and lines[-1] == '':
        lines.pop()
    return [x[:-1] if x.endswith('\r') else x for x in lines]


def _norm_text(s):
    return ' '.join(s.translate(QUOTE_FOLD).split())


def _json_strings(line):
    out = []

    def walk(v):
        if isinstance(v, str):
            out.append(v)
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    try:
        walk(json.loads(line))
    except ValueError:
        return ''
    return ' '.join(out)


def _unescape_json(t):
    """JSON string escapes read back as text (a quote cited inside a pretty-printed .json file)."""
    return re.sub(r'\\(["\\/])', r'\1', t).replace('\\n', ' ').replace('\\t', ' ')


def quote_found(quote, lines, segs, json_lines=False):
    """The quote appears inside one cited segment, comparing whitespace-collapsed text with quotation
    marks folded (' and " and typographic quotes are the same mark); JSON lines are also read decoded."""
    want = _norm_text(quote)
    for a, b in segs:
        chunk = lines[a - 1:b]
        joined = ' '.join(chunk)
        texts = [joined] + ([' '.join(_json_strings(x) for x in chunk), _unescape_json(joined)] if json_lines else [])
        if any(want in _norm_text(t) for t in texts):
            return True
    return False


class RefReader:
    """Reads cited files once per evaluation: repo files, the game folder, the manifest's folder and
    committed versions ('git:<rev>:<path>', read with git show). '~/' paths are never read."""

    def __init__(self, repo, game, base, committed_refs=None):
        self.repo, self.game, self.base, self.cache = Path(repo), game, base, {}
        self.committed_refs = committed_refs

    def lines(self, loc):
        if loc in self.cache:
            return self.cache[loc]
        data = None
        try:
            if loc[0] == 'git':
                if self.committed_refs is None:
                    p = subprocess.run(['git', '-C', str(self.repo), 'show', f'{loc[1]}:{loc[2]}'], capture_output=True)
                    data = p.stdout if p.returncode == 0 else None
                else:
                    data = self.committed_refs.get(f'git:{loc[1]}:{loc[2]}')
            else:
                p = {'repo': lambda: self.repo / loc[1],
                     'game': lambda: Path(self.game) / loc[1] if self.game else None,
                     'manifest': lambda: Path(self.base) / loc[1] if self.base else None}.get(loc[0], lambda: None)()
                if p is not None and p.is_file():
                    data = p.read_bytes()
        except OSError:
            data = None
        self.cache[loc] = None if data is None else _split_lines(data)
        return self.cache[loc]

    def repo_rel(self, loc):
        """Repository-relative posix path of a cited working-tree file, or None (game, git, outside)."""
        if loc[0] == 'repo':
            return posixpath.normpath(loc[1].replace('\\', '/'))
        if loc[0] == 'manifest' and self.base:
            rel = os.path.relpath(Path(self.base) / loc[1], self.repo)
            return None if rel.startswith('..') else rel.replace('\\', '/')
        return None


def all_refs(m):
    """Every citation in a manifest: values of keys ref/refs/evidence/reachEvidence/supportingEvidence and
    of any key ending in Ref or Evidence."""
    out = []

    def walk(v, path):
        if isinstance(v, dict):
            for k, x in v.items():
                if k in REF_KEYS or k.endswith(('Ref', 'Evidence')):
                    out.extend((path + '.' + k, r) for r in _refs(x) if isinstance(r, str))
                walk(x, path + '.' + k)
        elif isinstance(v, list):
            for i, x in enumerate(v):
                walk(x, f'{path}[{i}]')
    walk(m, '$')
    return out


def check_refs(raw, spec, repo, game, base, committed_refs=None):
    """Every citation exists and is long enough (listed when not); load-bearing ones must resolve to a
    durable file (repo, game folder or committed version, never '~/') and quotes must be at their lines,
    or the manifest is refused."""
    rd = RefReader(repo, game, base, committed_refs)
    out = {'checked': 0, 'unresolved': [], 'beyondEndOfFile': [], 'localContext': [], 'loadBearing': 0,
           'fatal': [], 'repoFiles': []}

    def one(ref):
        parsed = parse_ref(ref)
        if parsed is None:
            return 'not a path:line citation', None
        path, segs = parsed
        loc = ref_location(path)
        if loc[0] in ('absolute', 'invalid'):
            return f'{loc[0]} path', None
        if loc[0] == 'home':
            return 'home', None
        lines = rd.lines(loc)
        if lines is None:
            return 'file not found', None
        if any(a < 1 or b < a for a, b in segs) or max(b for _a, b in segs) > len(lines):
            return f'past end of file ({len(lines)} lines)', len(lines)
        return 'ok', (loc, lines, segs, path)

    for where, ref in all_refs(raw):
        st, x = one(ref)
        if st == 'ok':
            out['checked'] += 1
        elif st == 'home':
            out['localContext'].append({'at': where, 'ref': ref})
        elif st.startswith('past end'):
            out['beyondEndOfFile'].append({'at': where, 'ref': ref, 'fileLines': x})
        else:
            out['unresolved'].append({'at': where, 'ref': ref, 'why': st})
    files = set()
    for where, ref, quote in spec['loadBearing']:
        out['loadBearing'] += 1
        st, x = one(ref)
        if st == 'home':
            out['fatal'].append(f'{where}: {ref} is local context (~/), not durable evidence')
            continue
        if st != 'ok':
            out['fatal'].append(f'{where}: {ref} ({st})')
            continue
        loc, lines, segs, path = x
        rel = rd.repo_rel(loc)
        if rel:
            files.add(rel)
        if quote is not None and not quote_found(quote, lines, segs, path.lower().endswith(('.jsonl', '.json'))):
            out['fatal'].append(f'{where}: the quote is not at {ref}')
    out['repoFiles'] = sorted(files)
    return out


# ----------------------------------------------------------------------------- manifest

def _validate_ranges(rows, max_slot, label, names, lb):
    if not isinstance(rows, list) or not rows:
        raise GateError(f'{label}: ranges must be a non-empty list')
    out, expect = [], 0
    for i, r in enumerate(rows):
        lab = f'{label}[{i}]'
        name = _need(r, 'name', lab, str)
        if name.lower() in names:
            raise GateError(f'{lab}: duplicate range name {name!r}')
        names.add(name.lower())
        lo, hi = _int(r, 'lo', lab), _int(r, 'hi', lab)
        if lo != expect or hi < lo:
            raise GateError(f'{lab} {name}: ranges must tile 0-{max_slot} in order without gaps or overlaps '
                            f'(expected lo={expect}, got {lo}-{hi})')
        expect = hi + 1
        reach = _need(r, 'reach', lab, str)
        if reach not in REACH:
            raise GateError(f'{lab} {name}: reach {reach!r} is not one of {", ".join(REACH)}')
        required = _need(r, 'required', lab, bool)
        for k in ('action', 'approval', 'appearanceVersion', 'exportReceipt', 'reachEvidence'):
            _need(r, k, lab)          # every field present; null is allowed and means "none / not known"
        approval = r['approval']
        if approval is not None:
            if not isinstance(approval, dict) or not isinstance(approval.get('round'), str) or not _is_ref(approval.get('ref')):
                raise GateError(f'{lab} {name}: approval must be null or {{"round": str, "ref": "path:line"}}')
        evidence = _refs(r['reachEvidence'])
        if r['reachEvidence'] is not None and (not evidence or not all(_is_ref(e) for e in evidence)):
            raise GateError(f'{lab} {name}: reachEvidence must be null or path:line citation(s)')
        if not required:
            if reach in ALWAYS_REQUIRED:
                raise GateError(f'{lab} {name}: reach {reach!r} must be required (only a range with cited '
                                'evidence that it is never drawn may be required=false)')
            if not evidence:
                raise GateError(f'{lab} {name}: required=false needs reachEvidence citing the code that makes it '
                                'unreachable; without evidence set reach "unknown" and required true')
            lb.extend((f'{lab} {name}.reachEvidence', e, None) for e in evidence)
        out.append({'name': name, 'lo': lo, 'hi': hi, 'reach': reach, 'required': required,
                    'action': r['action'], 'approval': approval, 'appearanceVersion': r['appearanceVersion'],
                    'exportReceipt': r['exportReceipt'], 'reachEvidence': r['reachEvidence']})
    if expect != max_slot + 1:
        raise GateError(f'{label}: ranges end at {expect - 1}, not maxSlot {max_slot}')
    return out


def _validate_covers(kind, rows, ranges_by_name, bank_names, lb):
    if not isinstance(rows, list):
        raise GateError(f'{kind} must be a list')
    out, ids = [], set()
    for i, w in enumerate(rows):
        lab = f'{kind}[{i}]'
        wid = _need(w, 'id', lab, str)
        if wid in ids:
            raise GateError(f'{lab}: duplicate id {wid!r}')
        ids.add(wid)
        quote = _need(w, 'quote', lab, str)
        if not quote.strip():
            raise GateError(f'{lab}: the author quote must be verbatim and non-empty')
        if not DATE.match(_need(w, 'date', lab, str)):
            raise GateError(f'{lab}: date must be YYYY-MM-DD')
        if not _is_ref(_need(w, 'ref', lab, str)):
            raise GateError(f'{lab}: ref must be a path:line citation of where the quote was read')
        lb.append((f'{kind}.{wid}.ref', w['ref'], quote))
        classes = _need(w, 'classes', lab, list)
        if not classes or any(c not in COVERABLE for c in classes):
            raise GateError(f'{lab}: classes must be a non-empty subset of {list(COVERABLE)} (unknown bytes are never waivable)')
        banks = _bank_set(_need(w, 'banks', lab), lab, bank_names)
        rs = _need(w, 'ranges', lab, list)
        if not rs:
            raise GateError(f'{lab}: ranges must name at least one manifest range')
        names = []
        for j, rr in enumerate(rs):
            rl = f'{lab}.ranges[{j}]'
            nm = _need(rr, 'range', rl, str)
            m = ranges_by_name.get(nm.lower())
            if m is None:
                raise GateError(f'{rl}: no manifest range named {nm!r}')
            if (_int(rr, 'lo', rl), _int(rr, 'hi', rl)) != (m['lo'], m['hi']):
                raise GateError(f'{rl}: {nm} is {m["lo"]}-{m["hi"]} in the manifest, not {rr["lo"]}-{rr["hi"]}; '
                                'a waiver or acceptance applies only to an exact manifest range')
            names.append(m['name'])
        out.append({'id': wid, 'ranges': names, 'banks': banks, 'classes': list(classes), 'quote': quote,
                    'date': w['date'], 'ref': w['ref'], 'raw': w})
    return out


def _validate_fingerprint(fp, lab):
    if not isinstance(fp, dict) or fp.get('scheme') != FINGERPRINT_SCHEME or not HEX26.match(str(fp.get('ihdr', ''))) \
            or not HEX64.match(str(fp.get('prefixSha256', ''))) or not HEX64.match(str(fp.get('sha256', ''))):
        raise GateError(f'{lab}: pixelFingerprint must be {{"scheme": "{FINGERPRINT_SCHEME}", "ihdr": 26 hex, '
                        '"prefixSha256", "sha256"}} (coverage_gate.py --fingerprint <page.png>)')
    return {'ihdr': fp['ihdr'].upper(), 'prefixSha256': fp['prefixSha256'].upper(), 'sha256': fp['sha256'].upper()}


def validate_manifest(m):
    """Return a normalized spec, or raise GateError (exit 3)."""
    if not isinstance(m, dict) or m.get('schema') != SCHEMA:
        raise GateError(f'manifest schema must be {SCHEMA!r}')
    for where, ref in all_refs(m):
        loc = parse_ref(ref)
        if loc is not None and ref_location(loc[0])[0] in ('absolute', 'invalid'):
            raise GateError(f'{where}: {ref} is an absolute or invalid path; cite a repo-relative path, <game>/..., '
                            './... (manifest folder), git:<rev>:<path> or, for local context only, ~/...')
    lb = []                      # load-bearing citations: (where, ref, quote or None)
    unit = _need(m, 'unit', 'manifest', str)
    root = norm_rel(_need(m, 'installRoot', 'manifest', str))
    max_slot = _int(m, 'maxSlot', 'manifest')
    if max_slot < 0:
        raise GateError('manifest: maxSlot must be >= 0')
    b = _need(m, 'banks', 'manifest', dict)
    file = _need(b, 'file', 'banks', str)
    atlas_unit = _need(b, 'atlasUnit', 'banks', str)
    base = norm_rel(_need(b, 'base', 'banks', str))
    fill = _need(b, 'fill', 'banks', str)
    if fill not in FILL_MODES:
        raise GateError(f'banks.fill must be one of {FILL_MODES}')
    if not all(_is_ref(e) for e in _refs(_need(b, 'evidence', 'banks'))) or not _refs(b['evidence']):
        raise GateError('banks.evidence must cite the loader code (path:line) for the bank layout and fill')
    lb.extend(('banks.evidence', e, None) for e in _refs(b['evidence']))
    bd = _need(b, 'baseDrawn', 'banks', dict)
    base_drawn = _need(bd, 'value', 'banks.baseDrawn', bool)
    if not base_drawn:
        if not (_refs(bd.get('evidence')) and all(_is_ref(e) for e in _refs(bd.get('evidence')))):
            raise GateError('banks.baseDrawn.value=false needs evidence citing code that never draws the base bank')
        lb.extend(('banks.baseDrawn.evidence', e, None) for e in _refs(bd['evidence']))
    overlay_root = b.get('overlayRoot')
    overlays = _need(b, 'overlays', 'banks', list)
    expected = _int(b, 'expectedOverlayCount', 'banks')
    if any(not isinstance(o, str) for o in overlays) or len(overlays) != expected:
        raise GateError(f'banks.overlays lists {len(overlays)} banks; expectedOverlayCount is {expected}')
    if overlays and not isinstance(overlay_root, str):
        raise GateError('banks.overlayRoot is required when overlays are listed')
    overlays = [norm_rel(o) for o in overlays]
    if len({o.lower() for o in overlays}) != len(overlays) or 'base' in {o.lower() for o in overlays}:
        raise GateError('banks.overlays must be unique and must not be named "base"')
    bank_names = {'base'} | {o.lower() for o in overlays}

    names = set()
    ranges = _validate_ranges(_need(m, 'ranges', 'manifest'), max_slot, 'ranges', names, lb)
    extras = []
    for i, e in enumerate(m.get('extraBanks') or []):
        lab = f'extraBanks[{i}]'
        name = _need(e, 'name', lab, str)
        if name.lower() in bank_names:
            raise GateError(f'{lab}: duplicate bank name {name!r}')
        bank_names.add(name.lower())
        emax = _int(e, 'maxSlot', lab)
        absent = _need(e, 'absent', lab, str)
        if absent not in ('stock', 'refuse'):
            raise GateError(f'{lab}: absent must be "stock" (the game draws its own art) or "refuse"')
        drawn = _need(e, 'drawn', lab, dict)
        dval = _need(drawn, 'value', f'{lab}.drawn', bool)
        if not dval:
            if not (_refs(drawn.get('evidence')) and all(_is_ref(x) for x in _refs(drawn.get('evidence')))):
                raise GateError(f'{lab}: drawn=false needs evidence')
            lb.extend((f'{lab}.drawn.evidence', x, None) for x in _refs(drawn['evidence']))
        extras.append({'name': name, 'path': norm_rel(_need(e, 'path', lab, str)), 'file': _need(e, 'file', lab, str),
                       'atlasUnit': e.get('atlasUnit', atlas_unit), 'maxSlot': emax, 'absent': absent, 'drawn': dval,
                       'ranges': _validate_ranges(_need(e, 'ranges', lab), emax, f'{lab}.ranges', names, lb)})
    ranges_by_name = {r['name'].lower(): r for r in ranges}
    for e in extras:
        for r in e['ranges']:
            ranges_by_name[r['name'].lower()] = dict(r, bank=e['name'].lower())

    prov = _need(m, 'provenance', 'manifest', dict)
    sources = _need(prov, 'sources', 'provenance', list)
    if not sources:
        raise GateError('provenance.sources must name at least one source')
    ids, supplies = set(), {}
    for i, s in enumerate(sources):
        lab = f'provenance.sources[{i}]'
        sid = _need(s, 'id', lab, str)
        if sid in ids:
            raise GateError(f'{lab}: duplicate source id {sid!r}')
        ids.add(sid)
        cls = _need(s, 'class', lab, str)
        if cls not in ('current', 'legacy'):
            raise GateError(f'{lab}: class must be "current" or "legacy"')
        _need(s, 'appearanceVersion', lab)
        if not _is_ref(_need(s, 'ref', lab, str)):
            raise GateError(f'{lab}: ref must cite (path:line) why these bytes are this appearance')
        lb.append((f'{lab} {sid}.ref', s['ref'], None))
        if 'receipt' not in s and 'pages' not in s:
            raise GateError(f'{lab}: a source names a receipt (bound by receiptSha256) or a cited page list')
        if 'receipt' in s:
            _need(s, 'receipt', lab, str)
            if not HEX64.match(str(_need(s, 'receiptSha256', lab, str))):
                raise GateError(f'{lab}: receiptSha256 must be a sha256')
        for j, p in enumerate(s.get('pages') or []):
            pl = f'{lab}.pages[{j}]'
            if not HEX64.match(str(_need(p, 'sha256', pl, str))):
                raise GateError(f'{pl}: sha256 must be a sha256')
            if cls == 'current' and not HEX64.match(str(p.get('maskSha256', ''))):
                raise GateError(f'{pl}: a current page must also register its maskSha256')
            if not _is_ref(_need(p, 'ref', pl, str)):
                raise GateError(f'{pl}: ref must cite where this page hash was read')
            lb.append((pl + '.ref', p['ref'], None))
            if 'pixelFingerprint' in p:
                if cls != 'legacy':
                    raise GateError(f'{pl}: only a legacy page carries a pixelFingerprint')
                _validate_fingerprint(p['pixelFingerprint'], pl)
        if cls == 'current':
            # FP-2: bytes alone never make a range current; the source must say which ranges its pages carry.
            sup = _need(s, 'supplies', lab, dict)
            names_s = _need(sup, 'ranges', f'{lab}.supplies', list)
            if not names_s or not all(isinstance(x, str) for x in names_s):
                raise GateError(f'{lab}.supplies.ranges must list, by name, every manifest range this source\'s pages '
                                'carry (no wildcard)')
            srefs = _refs(_need(sup, 'ref', f'{lab}.supplies'))
            if not srefs or not all(_is_ref(x) for x in srefs):
                raise GateError(f'{lab}.supplies.ref must cite (path:line) what this export contains')
            lb.extend((f'{lab} {sid}.supplies.ref', x, None) for x in srefs)
            for nm in names_s:
                rr = ranges_by_name.get(nm.lower())
                if rr is None:
                    raise GateError(f'{lab}.supplies: no manifest range named {nm!r}')
                if rr['approval'] is None:
                    raise GateError(f'{lab}.supplies: {nm} has no approval; a range is certified current only with '
                                    'its approval on record')
                if rr['appearanceVersion'] != s['appearanceVersion']:
                    raise GateError(f'{lab}.supplies: {nm}.appearanceVersion is {rr["appearanceVersion"]!r}, not this '
                                    f'source\'s {s["appearanceVersion"]!r}; when an export replaces a range, update the '
                                    'range (approval, appearanceVersion, exportReceipt) in the same change')
                lb.append((f'ranges {rr["name"]}.approval.ref', rr['approval']['ref'], None))
            supplies[sid] = {'ranges': {x.lower() for x in names_s},
                             'banks': _bank_set(sup.get('banks', '*'), f'{lab}.supplies', bank_names)}
        elif 'supplies' in s:
            raise GateError(f'{lab}: only a current source supplies ranges')

    waivers = _validate_covers('waivers', _need(m, 'waivers', 'manifest'), ranges_by_name, bank_names, lb)
    interim = _validate_covers('interimAcceptances', _need(m, 'interimAcceptances', 'manifest'), ranges_by_name,
                               bank_names, lb)
    gaps = _need(m, 'gaps', 'manifest', list)
    return {'unit': unit, 'displayName': m.get('displayName') or unit, 'installRoot': root, 'maxSlot': max_slot,
            'file': file, 'atlasUnit': atlas_unit, 'base': base, 'baseDrawn': base_drawn, 'fill': fill,
            'overlayRoot': norm_rel(overlay_root) if overlays else None, 'overlays': overlays,
            'expectedOverlayCount': expected, 'ranges': ranges, 'extraBanks': extras, 'sources': sources,
            'supplies': supplies, 'waivers': waivers, 'interim': interim, 'gaps': gaps,
            'rangesByName': ranges_by_name, 'bankNames': bank_names, 'loadBearing': lb}


# ----------------------------------------------------------------------------- file view

def _clean_segments(t):
    """t with every segment cut at ':' and stripped of trailing dots and spaces (what Win32 writes)."""
    return '/'.join((seg.split(':')[0].rstrip(' .') or seg) for seg in t.split('/'))


def canonical_rel(game, target):
    """Game-relative path Windows actually writes for target (8.3 names expanded, trailing dots and
    spaces dropped, junctions followed), or None when it leaves the game folder."""
    try:
        groot = os.path.realpath(str(game))
        real = os.path.realpath(os.path.join(groot, *norm_rel(target).split('/')))
        rel = os.path.relpath(real, groot)
    except (OSError, ValueError):
        return None
    if rel == os.curdir or rel.startswith(os.pardir) or os.path.isabs(rel):
        return None
    return rel.replace(os.sep, '/')


def check_alias(game, target, roots):
    """FP-5: a target spelled through a Win32 alias of a registered art root is refused. touched() and the
    candidate view match spellings; Windows writes through the alias into the root."""
    t = norm_rel(target)
    real = canonical_rel(game, t)
    spelled = t.lower()
    hits = [r for r in roots if under(key(r), spelled) or under(key(r), _clean_segments(t).lower())
            or (real is not None and under(key(r), real.lower()))]
    if hits and (real is None or real.lower() != spelled or _clean_segments(t) != t):
        raise GateError(f'planned target {target} is written by Windows as {real or "a path outside the game folder"}: '
                        f'a Win32 alias (8.3 short name, trailing dot or space, stream or junction) under {hits[0]}; '
                        'spell the real path')
    return t


class View:
    """Files under ONE install root as the game will see them: the installed tree, with the planned
    installer writes (game-relative target -> source file) laid over it. Keys are case-insensitive,
    as on Windows; a write onto an existing name in another case replaces that file."""

    def __init__(self, game, install_root, overrides=()):
        self.game = Path(game)
        self.root = norm_rel(install_root)
        self.root_key = self.root.lower()
        self.files = {}
        base = self.game / self.root
        if base.is_dir():
            for dirpath, _dirs, filenames in os.walk(base):
                for fn in filenames:
                    p = Path(dirpath) / fn
                    rel = p.relative_to(base).as_posix()
                    self.files[rel.lower()] = {'rel': rel, 'path': p, 'origin': 'installed'}
        self.applied = []
        for target, source in overrides:
            t = check_alias(self.game, target, [self.root])
            if not under(self.root_key, t.lower()):
                continue
            rel = t[len(self.root) + 1:]
            prev = self.files.get(rel.lower())
            self.files[rel.lower()] = {'rel': prev['rel'] if prev else rel, 'path': Path(source), 'origin': 'bundle'}
            self.applied.append({'target': t, 'source': str(source), 'replaces': prev is not None})

    def get(self, rel):
        return self.files.get(key(rel))

    def read(self, rel):
        e = self.get(rel)
        if e is None:
            raise GateError(f'missing file {self.root}/{rel}')
        return e['path'].read_bytes()

    def head(self, rel, n):
        e = self.get(rel)
        with open(e['path'], 'rb') as f:
            return f.read(n)


def bundle_overrides(game, bundle, hasher=None):
    """(game-relative target, source) pairs exactly as tools/abi/install_abi_migration.py writes them:
    new-files.json rows (target <- bundle/source, hash-checked as the installer does) and, for each
    <Name>.receipt.json, bundle/<Name>.dll onto the receipt's input path. The bundle format has no
    deletions, so nothing is removed from the view."""
    game, bundle = Path(game).resolve(), Path(bundle).resolve()
    hasher = hasher or Hasher()
    pairs = []
    nf = bundle / 'new-files.json'
    if nf.exists():
        rows = load_json(nf.read_bytes(), 'new-files.json', strict_utf8=True)   # the installer reads utf-8
        if not isinstance(rows, list):
            raise GateError('new-files.json must be a list')
        for i, row in enumerate(rows):
            lab = f'new-files.json[{i}]'
            src = bundle / _need(row, 'source', lab, str)
            if not src.is_file():
                raise GateError(f'{lab}: bundle file {row["source"]} is missing')
            if hasher.file(src) != str(_need(row, 'sha256', lab, str)).upper():
                raise GateError(f'{lab}: {row["source"]} does not match new-files.json (the installer refuses it too)')
            pairs.append((norm_rel(_need(row, 'target', lab, str)), src))
    for rec_path in sorted(bundle.glob('*.receipt.json')):
        rec = load_json(rec_path.read_bytes(), rec_path.name, strict_utf8=True)
        migrated = bundle / (rec_path.name[:-len('.receipt.json')] + '.dll')
        src = Path(rec['input']['path']).resolve()
        rel = os.path.relpath(os.path.normcase(str(src)), os.path.normcase(str(game)))
        if rel.startswith('..') or os.path.isabs(rel):
            raise GateError(f'{rec_path.name}: input {src} is not inside the game folder')
        pairs.append((norm_rel(rel), migrated))
    if not pairs:
        raise GateError(f'no new-files.json or *.receipt.json in {bundle} (the installer refuses it too)')
    seen = {}
    for t, _s in pairs:
        if t.lower() in seen:
            raise GateError(f'bundle writes {t} twice')
        seen[t.lower()] = True
    return pairs


# ----------------------------------------------------------------------------- loader mirror

def loader_json_parse(s):
    """Port of the installed loader's Json.Parse (decompile 178aedb3 :1939-2160) for bank manifest.json.
    Raises ValueError where the loader throws. Numbers: a run of '+-0123456789.eE' read with
    double.TryParse(Float, Invariant), so NaN and Infinity are 'invalid value'; a number that overflows a
    double is refused too (fail closed: .NET Framework rejects it, .NET Core reads Infinity)."""
    pos, n = [0], len(s)
    simple = {'"': '"', '\\': '\\', '/': '/', 'b': '\b', 'f': '\f', 'n': '\n', 'r': '\r', 't': '\t'}

    def err(at, msg):
        return ValueError(f'{msg} at character {at}')

    def skip():
        while pos[0] < n and s[pos[0]] in ' \t\r\n\ufeff':
            pos[0] += 1

    def string():
        pos[0] += 1
        out = []
        while pos[0] < n:
            c = s[pos[0]]
            pos[0] += 1
            if c == '"':
                return ''.join(out)
            if c < ' ':
                raise err(pos[0], 'control character in a string')
            if c != '\\':
                out.append(c)
                continue
            if pos[0] >= n:
                break
            e = s[pos[0]]
            pos[0] += 1
            if e in simple:
                out.append(simple[e])
            elif e == 'u':
                hx = s[pos[0]:pos[0] + 4]
                t = hx.strip(NET_WHITE)      # int.TryParse(HexNumber) allows surrounding white space
                if len(hx) < 4 or not t or any(ch not in '0123456789abcdefABCDEF' for ch in t):
                    raise err(pos[0], 'invalid \\u escape')
                out.append(chr(int(t, 16)))
                pos[0] += 4
            else:
                raise err(pos[0], 'invalid escape')
        raise err(pos[0], 'unterminated string')

    def value(depth):
        if depth > 64:
            raise err(pos[0], 'nesting too deep')
        skip()
        if pos[0] >= n:
            raise err(pos[0], 'unexpected end')
        c = s[pos[0]]
        if c in '{[':
            close, obj = ('}', {}) if c == '{' else (']', [])
            pos[0] += 1
            skip()
            if pos[0] < n and s[pos[0]] == close:
                pos[0] += 1
                return obj
            while True:
                if c == '{':
                    skip()
                    if pos[0] >= n or s[pos[0]] != '"':
                        raise err(pos[0], 'expected a property name')
                    k = string()
                    skip()
                    if pos[0] >= n or s[pos[0]] != ':':
                        raise err(pos[0], "expected ':'")
                    pos[0] += 1
                    if k in obj:
                        raise err(pos[0], f"duplicate property '{k}'")
                    obj[k] = value(depth + 1)
                else:
                    obj.append(value(depth + 1))
                skip()
                if pos[0] >= n or s[pos[0]] != ',':
                    break
                pos[0] += 1
            if pos[0] < n and s[pos[0]] == close:
                pos[0] += 1
                return obj
            raise err(pos[0], f"expected ',' or '{close}'")
        if c == '"':
            return string()
        for word, v in (('true', True), ('false', False), ('null', None)):
            if s.startswith(word, pos[0]):
                pos[0] += len(word)
                return v
        start = pos[0]
        while pos[0] < n and s[pos[0]] in '+-0123456789.eE':
            pos[0] += 1
        tok = s[start:pos[0]]
        if not tok or not NET_NUMBER.match(tok):
            raise err(start, 'invalid value')
        v = float(tok)
        if not math.isfinite(v):
            raise err(start, 'invalid value (overflows a double)')
        return v

    r = value(0)
    skip()
    if pos[0] != n:
        raise err(pos[0], 'trailing text')
    return r


def _ltext(d, k, label):
    """AtlasManifest.Text: a non-empty JSON string."""
    v = d.get(k) if isinstance(d, dict) else None
    if not isinstance(v, str) or not v:
        raise GateError(f"{label}: manifest field '{k}' is missing or not text")
    return v


def _lint(d, k, label):
    """AtlasManifest.Int: a JSON number, whole, 0..2147483647."""
    v = d.get(k) if isinstance(d, dict) else None
    ok = (isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
          and 0 <= v <= INT32_MAX and v == math.floor(v))
    if not ok:
        raise GateError(f"{label}: manifest field '{k}' is missing or not a whole number")
    return int(v)


def _lhash(d, k, label):
    """AtlasManifest.Hash: 64 hex digits."""
    v = _ltext(d, k, label)
    if not HEX64.match(v):
        raise GateError(f"{label}: manifest field '{k}' is not a SHA-256")
    return v.upper()


def png_size(head, label):
    if len(head) < 24 or head[:4] != b'\x89PNG' or head[12:16] != b'IHDR':
        raise GateError(f'{label}: not a PNG file')
    return int.from_bytes(head[16:20], 'big', signed=True), int.from_bytes(head[20:24], 'big', signed=True)


def _net_int(v, label, i):
    """FrameTable.Int: int.TryParse(NumberStyles.Integer, Invariant) (decompile :6761-6768)."""
    if not INT_TEXT.match(v):
        raise GateError(f'{label}: frames.tsv line {i}: {v!r} is not an integer')
    x = int(v.strip(NET_WHITE))
    if not INT32_MIN <= x <= INT32_MAX:
        raise GateError(f'{label}: frames.tsv line {i}: {v!r} is not an integer (outside Int32)')
    return x


def _net_single(v, label, i):
    """FrameTable.Float: float.TryParse(NumberStyles.Float, Invariant), then NaN/Infinity refused
    (decompile :6770-6777). The value is rounded to single precision as the loader holds it. .NET Core
    rounds an over-range value to Infinity, .NET Framework (Mono) refuses anything above float.MaxValue
    as overflow; the gate refuses beyond SINGLE_LIMIT so that both runtimes agree with it."""
    if not FLOAT_TEXT.match(v):
        raise GateError(f'{label}: frames.tsv line {i}: {v!r} is not a finite number')
    d = float(v.strip(NET_WHITE))
    try:
        f = struct.unpack('<f', struct.pack('<f', d))[0]
    except OverflowError:
        f = math.inf
    if not math.isfinite(f) or abs(d) > SINGLE_LIMIT:
        raise GateError(f'{label}: frames.tsv line {i}: {v!r} is not a finite number in single precision')
    return f


def parse_frames(text, sizes, max_slot, label):
    """FrameTable.Parse (decompile 178aedb3 :6694-6758): same header, columns, ranges and duplicates."""
    lines = text.replace('\r\n', '\n').split('\n')
    if not lines or lines[0] != FRAMES_HEADER:
        raise GateError(f'{label}: frames.tsv must start with the header {FRAMES_HEADER!r}')
    normal, alt = {}, {}
    for i, line in enumerate(lines[1:], start=2):
        if not line:
            continue
        c = line.split('\t')
        if len(c) != 10:
            raise GateError(f'{label}: frames.tsv line {i}: expected 10 columns')
        slot, a, page, x, y, w, h = (_net_int(v, label, i) for v in c[:7])
        _net_single(c[7], label, i)
        _net_single(c[8], label, i)
        ppu = _net_single(c[9], label, i)
        if not 0 <= slot <= max_slot:
            raise GateError(f'{label}: frames.tsv line {i}: slot {slot} is outside 0-{max_slot}')
        if a not in (0, 1):
            raise GateError(f'{label}: frames.tsv line {i}: alt must be 0 or 1')
        if not 0 <= page < len(sizes):
            raise GateError(f'{label}: frames.tsv line {i}: page {page} does not exist')
        pw, ph = sizes[page]
        if w <= 0 or h <= 0 or x < 0 or y < 0 or x + w > pw or y + h > ph:
            raise GateError(f'{label}: frames.tsv line {i}: rectangle lies outside page {page}')
        if not ppu > MIN_PPU:     # the loader refuses ppu <= 0f; tiny values may parse to 0 on another runtime
            raise GateError(f'{label}: frames.tsv line {i}: pixels per unit must be positive (above {MIN_PPU:g})')
        table = alt if a else normal
        if slot in table:
            raise GateError(f'{label}: frames.tsv line {i}: slot {slot}{"x" if a else ""} appears twice (duplicate key)')
        table[slot] = page
    if not normal and not alt:
        raise GateError(f'{label}: frames.tsv has no frames')
    return normal, alt


def load_bank(view, hasher, name, rel, file, atlas_unit, max_slot, format_context=None):
    if format_context is not None:
        _require_format_context(format_context)
    if format_context is not None and format_context.dds_mode:
        return format_context.load_bank(sys.modules[__name__], view, hasher, name, rel, file, atlas_unit, max_slot)
    """AtlasManifest.ReadVerified / DemandLoader.Load (decompile 178aedb3 :1745-1880, :15341-15428) without
    decoding pixels: every check the loader makes before a bank is accepted. Any failure is a refusal."""
    label = f'bank {name} ({view.root}/{rel})'
    raw = view.read(f'{rel}/manifest.json')
    try:      # FP-1: the loader's own JSON reader first; Python's alone accepts NaN/Infinity and deeper nesting
        loader_json_parse(raw.decode('utf-8-sig'))
    except (ValueError, UnicodeDecodeError) as e:
        raise GateError(f'{label}: manifest.json is rejected by the loader\'s JSON reader ({e}); the bank would not load') from None
    doc = load_json(raw, f'{label} manifest.json')
    if not isinstance(doc, dict) or _ltext(doc, 'schema', label) != ATLAS_SCHEMA:
        raise GateError(f'{label}: manifest schema is not {ATLAS_SCHEMA!r}')
    if _ltext(doc, 'unit', label) != atlas_unit or _ltext(doc, 'file', label) != file:
        raise GateError(f'{label}: manifest is for {doc.get("unit")}/{doc.get("file")}, expected {atlas_unit}/{file}')
    pages = doc.get('pages')
    if not isinstance(pages, list) or not pages:
        raise GateError(f'{label}: manifest lists no pages')
    normal_count, alt_count, frames_hash = _lint(doc, 'normal', label), _lint(doc, 'alternate', label), _lhash(doc, 'framesSha256', label)
    infos, sizes = [], []
    for i, p in enumerate(pages):
        if not isinstance(p, dict):
            raise GateError(f'{label}: manifest page {i} is not an object')
        plab = f'{label} page{i}'
        pname, pmask = _ltext(p, 'name', plab), _ltext(p, 'mask', plab)
        pw, ph = _lint(p, 'width', plab), _lint(p, 'height', plab)
        want_c, want_m = _lhash(p, 'sha256', plab), _lhash(p, 'maskSha256', plab)
        if pname != f'page{i}.png' or pmask != f'page{i}_m.png':
            raise GateError(f'{label}: manifest page {i} must be page{i}.png/page{i}_m.png')
        info = {'bank': name, 'page': i, 'name': pname}
        got = []
        for fname, field, want in ((pname, 'sha256', want_c), (pmask, 'maskSha256', want_m)):
            e = view.get(f'{rel}/{fname}')
            if e is None:
                raise GateError(f'{label}: missing {fname}')
            size = png_size(view.head(f'{rel}/{fname}', 24), f'{label} {fname}')
            actual = hasher.file(e['path'])
            if actual != want:
                raise GateError(f'{label}: {fname} does not match its manifest hash (the loader rejects the bank)')
            got.append(size)
            info[field] = actual
            info['origin' if field == 'sha256' else 'maskOrigin'] = e['origin']
            if field == 'sha256':
                info['path'] = e['path']
        if got[0] != got[1]:
            raise GateError(f'{label}: page{i}.png and page{i}_m.png differ in size')
        if got[0] != (pw, ph):
            raise GateError(f'{label}: page{i}.png is {got[0][0]}x{got[0][1]}; the manifest says {pw}x{ph}')
        if not (0 < pw <= 4096 and 0 < ph <= 4096):
            raise GateError(f'{label}: page{i}.png is {pw}x{ph}, outside the atlas limits')
        infos.append(info)
        sizes.append((pw, ph))
    if view.get(f'{rel}/page{len(pages)}.png') is not None:
        raise GateError(f'{label}: page{len(pages)}.png exists but the manifest lists {len(pages)} page(s)')
    frames = view.read(f'{rel}/frames.tsv')
    if sha_bytes(frames) != frames_hash:
        raise GateError(f'{label}: frames.tsv does not match its manifest hash')
    try:
        text = frames.decode('utf-8')
    except UnicodeDecodeError:
        raise GateError(f'{label}: frames.tsv is not UTF-8') from None
    normal, alt = parse_frames(text, sizes, max_slot, label)
    if len(normal) != normal_count or len(alt) != alt_count:
        raise GateError(f'{label}: frames.tsv has {len(normal)} + {len(alt)} frames; the manifest says '
                        f'{normal_count} + {alt_count}')
    used = Counter(normal.values()) + Counter(alt.values())
    for info in infos:
        info['frames'] = used.get(info['page'], 0)
    return {'name': name, 'rel': rel, 'present': True, 'normal': normal, 'alt': alt, 'pages': infos,
            'manifestSha256': sha_bytes(raw), 'framesSha256': sha_bytes(frames),
            'origin': sorted({view.get(f'{rel}/frames.tsv')['origin'], view.get(f'{rel}/manifest.json')['origin']})}


def discover_overlays(view, spec):
    """Overlay banks present in the view: every '<overlayRoot>/<name>/<file>/' directory that holds a file."""
    if not spec['overlayRoot']:
        return set()
    pat = re.compile('^' + re.escape(spec['overlayRoot'].lower()) + '/(.+)/' + re.escape(spec['file'].lower()) + '/[^/]+$')
    return {m.group(1) for k in view.files for m in [pat.match(k)] if m}


# ----------------------------------------------------------------------------- pixel fingerprint

def _png_chunks(f, label):
    if f.read(8) != b'\x89PNG\r\n\x1a\n':
        raise GateError(f'{label}: not a PNG file')
    while True:
        hdr = f.read(8)
        if len(hdr) < 8:
            return
        ln, kind = int.from_bytes(hdr[:4], 'big'), hdr[4:]
        data = f.read(ln)
        f.read(4)
        if len(data) < ln:
            raise GateError(f'{label}: truncated PNG chunk')
        yield kind, data
        if kind == b'IEND':
            return


def png_fingerprint(path, prefix_only=False):
    """FP-2 pixel fingerprint of a colour page: sha256 of the IHDR data plus the zlib-decompressed IDAT
    stream (the filtered scanlines), and the same over only the first 256 KiB of scanlines. It is equal
    for a re-save that keeps the scanlines (other compression level or IDAT chunking, ancillary chunks
    added or dropped) and different after re-filtering, re-packing, cropping or a format change; those
    are caught by 'supplies' instead."""
    label = str(path)
    pre, full = hashlib.sha256(), hashlib.sha256()
    d, ihdr, got = zlib.decompressobj(), None, 0

    def feed(out):
        nonlocal got
        if got < PREFIX_BYTES:
            pre.update(out[:PREFIX_BYTES - got])
        got += len(out)
        full.update(out)

    with open(path, 'rb') as f:
        for kind, data in _png_chunks(f, label):
            if ihdr is None:
                if kind != b'IHDR' or len(data) != 13:
                    raise GateError(f'{label}: IHDR is not the first chunk')
                ihdr = data
                pre.update(data)
                full.update(data)
                continue
            if kind != b'IDAT':
                continue
            buf = data
            while True:
                try:
                    out = d.decompress(buf, 1 << 20)
                except zlib.error as e:
                    raise GateError(f'{label}: IDAT does not decompress ({e})') from None
                buf = d.unconsumed_tail
                feed(out)
                if prefix_only and got >= PREFIX_BYTES:
                    return {'scheme': FINGERPRINT_SCHEME, 'ihdr': ihdr.hex().upper(),
                            'prefixSha256': pre.hexdigest().upper(), 'sha256': None}
                if not buf and len(out) < (1 << 20):
                    break
    if ihdr is None:
        raise GateError(f'{label}: no IHDR')
    feed(d.flush())
    return {'scheme': FINGERPRINT_SCHEME, 'ihdr': ihdr.hex().upper(), 'prefixSha256': pre.hexdigest().upper(),
            'sha256': None if prefix_only else full.hexdigest().upper()}


def png_ihdr(path):
    with open(path, 'rb') as f:
        head = f.read(33)
    if len(head) < 33 or head[:8] != b'\x89PNG\r\n\x1a\n' or head[12:16] != b'IHDR':
        return None
    return head[16:29].hex().upper()


# ----------------------------------------------------------------------------- provenance

def load_sources(spec, repo, game, base, hasher):
    """current: page hash -> set of current source ids; legacy: hash -> source id; legacy fingerprints."""
    current, legacy, info, fps = {}, {}, [], []
    for s in spec['sources']:
        hashes, detail = set(), {'id': s['id'], 'class': s['class'], 'appearanceVersion': s['appearanceVersion'], 'ref': s['ref']}
        if 'receipt' in s:
            path = resolve_path(repo, s['receipt'], game, base)
            if not path.is_file():
                raise GateError(f'provenance source {s["id"]}: receipt {s["receipt"]} is missing')
            data = path.read_bytes()
            if text_sha(data) != s['receiptSha256'].upper():
                raise GateError(f'provenance source {s["id"]}: {s["receipt"]} is not the receipt the manifest names '
                                f'(LF-normalized sha256 {text_sha(data)[:16]}..., manifest says {s["receiptSha256"][:16]}...)')
            doc = load_json(data, s['receipt'])
            field = s.get('filesField', 'installedFiles')
            rows = doc.get(field) if isinstance(doc, dict) else None
            if not isinstance(rows, list):
                raise GateError(f'provenance source {s["id"]}: {s["receipt"]} has no list {field!r}')
            prefix = key(s.get('targetPrefix') or spec['installRoot'])
            suffixes = tuple(x.lower() for x in s.get('targetSuffixes', ['.png']))
            for row in rows:
                t = key(row['target'])
                if under(prefix, t) and t.endswith(suffixes):
                    if not HEX64.match(str(row.get('sha256', ''))):
                        raise GateError(f'provenance source {s["id"]}: {row["target"]} has no sha256')
                    hashes.add(row['sha256'].upper())
            detail.update({'receipt': s['receipt'], 'receiptSha256': s['receiptSha256'].upper(), 'filesField': field,
                           'targetPrefix': prefix, 'targetSuffixes': list(suffixes)})
        for p in s.get('pages') or []:
            hashes.add(p['sha256'].upper())
            if p.get('maskSha256'):
                hashes.add(p['maskSha256'].upper())
            if p.get('pixelFingerprint'):
                fps.append(dict(_validate_fingerprint(p['pixelFingerprint'], s['id']), source=s['id'],
                                pageSha256=p['sha256'].upper()))
        if not hashes:
            raise GateError(f'provenance source {s["id"]} registers no page hashes')
        detail['hashes'] = len(hashes)
        if s['class'] == 'current':
            sup = spec['supplies'][s['id']]
            detail['supplies'] = {'ranges': sorted(sup['ranges']), 'banks': '*' if sup['banks'] is None else sorted(sup['banks'])}
        info.append(detail)
        for h in hashes:
            if s['class'] == 'current':
                current.setdefault(h, set()).add(s['id'])
            else:
                legacy.setdefault(h, s['id'])
    both = sorted(set(current) & set(legacy))
    if both:
        raise GateError(f'page hash(es) registered both current and legacy: {[h[:16] for h in both]}')
    return current, legacy, info, fps


def classify_page(info, current, legacy):
    """Bytes decide the page class: 'current' needs one current source registering the colour page AND its
    mask; 'legacy' a legacy colour page; anything else is 'unknown'. Ranges are checked per slot."""
    c, mk = info['sha256'], info['maskSha256']
    if c in legacy:
        return 'legacy', (legacy[c],), 'bytes'
    common = current.get(c, set()) & current.get(mk, set())
    if common:
        return 'current', tuple(sorted(common)), 'bytes'
    return 'unknown', (), None


def apply_fingerprints(banks, fps):
    """Verify each registered legacy fingerprint against its page when that page is present, then mark any
    other colour page with the same pixels (IHDR + scanlines) legacy."""
    if not fps:
        return
    by_ihdr = {}
    for fp in fps:
        by_ihdr.setdefault(fp['ihdr'], []).append(fp)
    verified = set()
    for b in banks:
        for p in b['pages']:
            mine = [fp for fp in fps if fp['pageSha256'] == p['sha256']]
            if mine and p['sha256'] not in verified:
                got = png_fingerprint(p['path'])
                for fp in mine:
                    if (got['ihdr'], got['prefixSha256'], got['sha256']) != (fp['ihdr'], fp['prefixSha256'], fp['sha256']):
                        raise GateError(f'legacy source {fp["source"]}: pixelFingerprint of page {p["sha256"][:16]}... does '
                                        'not match its bytes (coverage_gate.py --fingerprint)')
                verified.add(p['sha256'])
            if p['class'] == 'legacy' or mine:
                continue
            ihdr = png_ihdr(p['path'])
            cands = by_ihdr.get(ihdr) or []
            if not cands:
                continue
            pre = png_fingerprint(p['path'], prefix_only=True)['prefixSha256']
            cands = [fp for fp in cands if fp['prefixSha256'] == pre]
            if not cands:
                continue
            whole = png_fingerprint(p['path'])['sha256']
            hit = next((fp for fp in cands if fp['sha256'] == whole), None)
            if hit:
                p['class'], p['sources'], p['via'] = 'legacy', (hit['source'],), 'pixelFingerprint'


# ----------------------------------------------------------------------------- evaluation

def _cover_index(covers):
    idx = {}
    for c in covers:
        for r in c['ranges']:
            for cls in c['classes']:
                idx.setdefault((r.lower(), cls), []).append(c)
    return idx


def _covered(idx, rng, bank, cls):
    for c in idx.get((rng.lower(), cls), ()):
        if c['banks'] is None or bank.lower() in c['banks']:
            return c
    return None


def _empty_slots():
    return {'current': 0, 'legacy': 0, 'stock': 0, 'unknown': 0, 'waived': {'legacy': 0, 'stock': 0},
            'interimAccepted': {'legacy': 0, 'stock': 0}, 'failing': {'legacy': 0, 'stock': 0, 'unknown': 0}}


def _add_slots(t, s):
    for k in CLASSES:
        t[k] += s[k]
    for k in ('waived', 'interimAccepted', 'failing'):
        for c, n in s[k].items():
            t[k][c] += n


def _finish_totals(t):
    t['unwaived'] = {c: t[c] - t['waived'][c] for c in COVERABLE}
    t['failingTotal'] = sum(t['failing'].values())
    t['slots'] = sum(t[c] for c in CLASSES)
    return t


def prepare(manifest_path, repo=REPO, game=None, manifest_bytes=None, format_context=None):
    """Everything the evaluation takes from the repository, read ONCE: manifest bytes, the validated spec,
    the provenance hash tables and the citation check. The installer re-uses this context for the
    post-write readback, so a later edit in the shared checkout cannot change what was certified (RU-3)."""
    committed_refs = None
    if format_context is not None:
        _require_format_context(format_context)
        committed_refs = format_context.history_refs()
    repo = Path(repo)
    mbytes = Path(manifest_path).read_bytes() if manifest_bytes is None else manifest_bytes
    raw = load_json(mbytes, f'manifest {Path(manifest_path).name}')
    spec = validate_manifest(raw)
    base = Path(manifest_path).resolve().parent
    current, legacy, info, fps = load_sources(spec, repo, game, base, Hasher())
    refcheck = check_refs(raw, spec, repo, game, base, committed_refs)
    if refcheck['fatal']:
        raise GateError('load-bearing citation(s) do not hold: ' + '; '.join(refcheck['fatal'][:6]) +
                        (f' (+{len(refcheck["fatal"]) - 6} more)' if len(refcheck['fatal']) > 6 else ''))
    return {'path': str(manifest_path), 'bytes': mbytes, 'sha256': text_sha(mbytes), 'raw': raw, 'spec': spec,
            'current': current, 'legacy': legacy, 'sourceInfo': info, 'fingerprints': fps, 'refCheck': refcheck,
            'repo': repo, 'base': base}


def _require_format_context(context):
    # Explicit issued context only; the ordinary PNG gate never imports the DDS factory.
    module = sys.modules.get('dds_coverage')
    if module is None or type(context) is not getattr(module, 'DdsCoverageContext', None):
        raise GateError('Unissued DDS transport format context')
    try:
        context.assert_issued()
    except (RuntimeError, AttributeError) as error:
        raise GateError('Unissued DDS transport format context: ' + str(error)) from None


def _validate_format_context(context, game, ctx):
    _require_format_context(context)
    try:
        context.assert_for_gate(Path(__file__), game, ctx)
    except (RuntimeError, OSError, KeyError, TypeError, ValueError) as error:
        raise GateError('DDS transport context refused: ' + str(error)) from None


def evaluate_view(ctx, game, overrides=(), bundle=None, format_context=None):
    """Run the gate on one file view. Returns the report (exitCode 0 or 2); raises GateError for a refusal."""
    if format_context is not None:
        _validate_format_context(format_context, game, ctx)
    spec, current, legacy = ctx['spec'], ctx['current'], ctx['legacy']
    game = Path(game)
    if not game.is_dir():
        raise GateError(f'game folder {game} does not exist')
    hasher = Hasher()
    view = View(game, spec['installRoot'], overrides)
    if format_context is not None:
        format_context.filter_view(view)
    for a in view.applied:
        a['sha256'] = hasher.file(a['source'])

    found = discover_overlays(view, spec)
    wanted = {o.lower(): o for o in spec['overlays']}
    missing, extra = sorted(set(wanted) - found), sorted(found - set(wanted))
    if missing or extra:
        raise GateError(f'overlay banks under {spec["installRoot"]}/{spec["overlayRoot"]}: expected exactly '
                        f'{spec["expectedOverlayCount"]}; missing {missing}, unexpected {extra}')
    if len(found) != spec['expectedOverlayCount']:
        raise GateError(f'found {len(found)} overlay banks, expectedOverlayCount is {spec["expectedOverlayCount"]}')

    base = load_bank(view, hasher, 'base', spec['base'], spec['file'], spec['atlasUnit'], spec['maxSlot'], format_context)
    banks = [dict(base, kind='base', drawn=spec['baseDrawn'], ranges=spec['ranges'], fillFrom=None)]
    for o in spec['overlays']:
        b = load_bank(view, hasher, o, f'{spec["overlayRoot"]}/{o}/{spec["file"]}', spec['file'], spec['atlasUnit'], spec['maxSlot'], format_context)
        banks.append(dict(b, kind='overlay', drawn=True, ranges=spec['ranges'],
                          fillFrom=base if spec['fill'] == 'base-into-null-overlay-slots' else None))
    for e in spec['extraBanks']:
        has_any = any(k.startswith(key(e['path']) + '/') for k in view.files)
        if has_any:
            b = load_bank(view, hasher, e['name'], e['path'], e['file'], e['atlasUnit'], e['maxSlot'], format_context)
        elif e['absent'] == 'refuse':
            raise GateError(f'extra bank {e["name"]} ({e["path"]}) is missing')
        else:
            b = {'name': e['name'], 'rel': e['path'], 'present': False, 'normal': {}, 'alt': {}, 'pages': [],
                 'manifestSha256': None, 'framesSha256': None, 'origin': []}
        banks.append(dict(b, kind='extra', drawn=e['drawn'], ranges=e['ranges'], fillFrom=None, maxSlot=e['maxSlot']))

    if format_context is not None and format_context.dds_mode:
        format_context.inherit_pages(banks)
    else:
        for b in banks:
            for p in b['pages']:
                p['class'], p['sources'], p['via'] = classify_page(p, current, legacy)
        apply_fingerprints(banks, ctx['fingerprints'])
        if format_context is not None:
            for b in banks: format_context.original_bank(b)
    page_class, page_sha = {}, {}
    for b in banks:
        for p in b['pages']:
            page_class[(b['name'], p['page'])] = (p['class'], p['sources'], p['via'])
            page_sha[(b['name'], p['page'])] = p['sha256'][:16]

    supplies, slot_cache = spec['supplies'], {}

    def slot_class(pk, rname):
        """(class, source, unknown reason) of a frame on page pk serving range rname."""
        ck = (pk, rname)
        if ck not in slot_cache:
            cls, srcs, via = page_class[pk]
            if cls == 'current':
                hit = next((sid for sid in srcs if rname.lower() in supplies[sid]['ranges'] and
                            (supplies[sid]['banks'] is None or pk[0].lower() in supplies[sid]['banks'])), None)
                slot_cache[ck] = ('current', hit, None) if hit else ('unknown', None, 'rangeNotSupplied')
            elif cls == 'legacy':
                slot_cache[ck] = ('legacy', srcs[0], None)
            else:
                slot_cache[ck] = ('unknown', None, 'unregisteredBytes')
        return slot_cache[ck]

    waiver_idx, interim_idx = _cover_index(spec['waivers']), _cover_index(spec['interim'])
    applied_w, applied_i = Counter(), Counter()
    scopes = {s: _empty_slots() for s in ('all', 'overlays', 'base', 'extra')}
    by_request = {s: {'normal': Counter(), 'alternate': Counter()} for s in ('all', 'overlays', 'base', 'extra')}
    unrequired = {s: Counter() for s in ('all', 'overlays', 'base', 'extra')}
    agg = {}            # range name -> aggregated slots over drawn banks (for the notice line)
    bank_reports = []
    sig = hashlib.sha256()
    retained = hashlib.sha256() if format_context is not None else None
    pages_by_key = {(b['name'], p['page']): p for b in banks for p in b['pages']} if retained is not None else None
    for b in banks:
        scope = {'base': 'base', 'overlay': 'overlays', 'extra': 'extra'}[b['kind']]
        max_slot = b.get('maxSlot', spec['maxSlot'])
        fb = b['fillFrom']
        franges = []
        for r in b['ranges']:
            n_cnt, a_cnt, src_cnt, why = Counter(), Counter(), Counter(), Counter()
            slots, filled, seq = _empty_slots(), 0, []
            for s in range(r['lo'], min(r['hi'], max_slot) + 1):
                n = (b['name'], b['normal'][s]) if s in b['normal'] else None
                a = (b['name'], b['alt'][s]) if s in b['alt'] else None
                if fb is not None:   # UnitsPlugin fill (decompile :11168-11177): null overlay slots take the base FrameArt
                    if n is None and s in fb['normal']:
                        n = ('base', fb['normal'][s])
                    if a is None and s in fb['alt']:
                        a = ('base', fb['alt'][s])
                a_is_alt = a is not None
                a = a if a is not None else n   # draw hook (decompile :12408): Alternate[s] ?? Normal[s]
                cn, sn, rn = slot_class(n, r['name']) if n else ('stock', None, None)
                ca, sa, ra = slot_class(a, r['name']) if a else ('stock', None, None)
                seq.append(f'{page_sha[n] if n else "-"}/{page_sha[a] if a else "-"}')
                if retained is not None:
                    retained.update(json.dumps([b['name'], r['name'], r['lo'], r['hi'], r['required'], b['drawn'], s,
                        format_context.descriptor(pages_by_key, n, s, False),
                        format_context.descriptor(pages_by_key, a, s, a_is_alt), cn, sn, rn, ca, sa, ra],
                        sort_keys=True, separators=(',', ':')).encode())
                n_cnt[cn] += 1
                a_cnt[ca] += 1
                for reason in (rn, ra):
                    if reason:
                        why[reason] += 1
                if n is not None and n[0] != b['name']:
                    filled += 1
                for sid in {sn, sa} - {None}:
                    src_cnt[sid] += 1
                worst = cn if ORDER[cn] >= ORDER[ca] else ca
                slots[worst] += 1
                if not r['required']:
                    continue
                if worst in COVERABLE:
                    w = _covered(waiver_idx, r['name'], b['name'], worst)
                    i = None if w else _covered(interim_idx, r['name'], b['name'], worst)
                    if w:
                        slots['waived'][worst] += 1
                        applied_w[w['id']] += 1
                    elif i:
                        slots['interimAccepted'][worst] += 1
                        applied_i[i['id']] += 1
                    else:
                        slots['failing'][worst] += 1
                elif worst == 'unknown':
                    slots['failing']['unknown'] += 1
            row = {'name': r['name'], 'lo': r['lo'], 'hi': r['hi'], 'reach': r['reach'], 'required': r['required'],
                   'normal': {c: n_cnt[c] for c in CLASSES}, 'alternate': {c: a_cnt[c] for c in CLASSES},
                   'slots': slots, 'filledFromBase': filled, 'resolvedSources': dict(sorted(src_cnt.items())),
                   'unknownRequests': dict(sorted(why.items()))}
            franges.append(row)
            # resolutionSha256: which page BYTES every slot of every bank resolves to, for both requests.
            sig.update(json.dumps([b['name'], r['name'], row['normal'], row['alternate'], row['resolvedSources']],
                                  sort_keys=True).encode())
            sig.update('|'.join(seq).encode())
            if not b['drawn']:
                continue
            for sc in (scope, 'all'):
                if r['required']:
                    _add_slots(scopes[sc], slots)
                    by_request[sc]['normal'].update(n_cnt)
                    by_request[sc]['alternate'].update(a_cnt)
                else:
                    unrequired[sc].update({c: slots[c] for c in CLASSES})
            if r['required']:
                g = agg.setdefault(r['name'], {'range': r, 'slots': _empty_slots(), 'banks': set(), 'why': Counter()})
                _add_slots(g['slots'], slots)
                g['why'].update(why)
                if slots['current'] != sum(slots[c] for c in CLASSES):
                    g['banks'].add(b['name'])
        for p in b['pages']:
            sig.update(json.dumps([b['name'], p['page'], p['sha256'], p['maskSha256'], p['class']]).encode())
        bank_reports.append({'bank': b['name'], 'kind': b['kind'], 'drawn': b['drawn'], 'present': b['present'],
                             'path': f'{spec["installRoot"]}/{b["rel"]}', 'origin': b['origin'],
                             'manifestSha256': b['manifestSha256'], 'framesSha256': b['framesSha256'],
                             'frames': {'normal': len(b['normal']), 'alternate': len(b['alt'])},
                             'pages': [{k: (list(v) if k == 'sources' else v) for k, v in p.items() if k != 'path'}
                                       for p in b['pages']],
                             'unreferencedPages': [p['name'] for p in b['pages'] if not p['frames']],
                             'ranges': franges})
    for sc in scopes:
        _finish_totals(scopes[sc])
    failing = scopes['all']['failingTotal']
    exit_code = EXIT_PASS if failing == 0 else EXIT_RED
    used_interim = [c for c in spec['interim'] if applied_i[c['id']]]
    first = notice_line(spec, agg, exit_code, used_interim, applied_w)
    report = {
        'schema': REPORT_SCHEMA,
        'generatedAt': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
        'verdict': 'PASS' if exit_code == EXIT_PASS else 'RED', 'exitCode': exit_code, 'firstLine': first,
        'mode': 'candidate' if view.applied or bundle else 'installed',
        'manifest': {'path': ctx['path'], 'sha256': ctx['sha256'], 'unit': spec['unit'],
                     'installRoot': spec['installRoot'], 'maxSlot': spec['maxSlot'], 'fill': spec['fill']},
        'inputs': {'game': str(game), 'bundle': str(bundle) if bundle else None, 'overlay': view.applied},
        'provenanceSources': ctx['sourceInfo'],
        'decision': 'PASS when no drawn bank has a required slot that is unknown, or legacy/stock without a '
                    'waiver or interim acceptance; a slot takes the worse class of its normal and alternate request; '
                    'a frame is current only when a current source registers its page bytes and supplies its range.',
        'totals': scopes, 'totalsByRequest': {sc: {k: dict(v) for k, v in d.items()} for sc, d in by_request.items()},
        'unrequiredTotals': {sc: dict(v) for sc, v in unrequired.items()},
        'waiversApplied': {w['id']: applied_w[w['id']] for w in spec['waivers']},
        'interimAcceptancesApplied': {c['id']: applied_i[c['id']] for c in spec['interim']},
        'stillLegacyOrStock': notice_items(agg),
        'pageHashes': [{'bank': b['bank'], 'page': p['page'], 'name': p['name'], 'sha256': p['sha256'],
                        'maskSha256': p['maskSha256'], 'class': p['class'], 'sources': p['sources'], 'via': p['via'],
                        'origin': p['origin'], 'frames': p['frames']} for b in bank_reports for p in b['pages']],
        'resolutionSha256': sig.hexdigest().upper(),
        'refCheck': {k: v for k, v in ctx['refCheck'].items() if k != 'fatal'},
        'gaps': spec['gaps'],
        'banks': bank_reports,
    }
    if format_context is not None:
        format_context.finish(report, retained.hexdigest())
    return report


def evaluate(manifest_path, game, overrides=(), repo=REPO, bundle=None):
    """prepare() + evaluate_view(); raises GateError for a refusal."""
    return evaluate_view(prepare(manifest_path, repo, game), game, overrides, bundle)


def notice_items(agg):
    items = []
    for name, g in agg.items():
        r, s = g['range'], g['slots']
        for cls in ('legacy', 'stock', 'unknown'):
            if not s[cls]:
                continue
            items.append({'range': name, 'lo': r['lo'], 'hi': r['hi'], 'action': r['action'], 'class': cls, 'slots': s[cls],
                          'banks': len(g['banks']), 'failing': s['failing'].get(cls, 0),
                          'waived': s['waived'].get(cls, 0), 'interimAccepted': s['interimAccepted'].get(cls, 0),
                          'unknownRequests': dict(g['why']) if cls == 'unknown' else {}})
    return items


def notice_line(spec, agg, exit_code, used_interim, applied_w):
    """The install notice's first line (REPORT.md acceptance 4)."""
    still, waived, unknown = [], [], []
    for it in notice_items(agg):
        where = f'{it["range"]} {it["lo"]}-{it["hi"]}'
        if it['class'] == 'unknown':
            why = it['unknownRequests']
            what = ' or '.join(t for t, k in (('unregistered page bytes', 'unregisteredBytes'),
                                              ('page bytes not registered for this range', 'rangeNotSupplied'))
                               if why.get(k)) or 'unregistered page bytes'
            unknown.append(f'{where} {what} ({it["slots"]} slots in {it["banks"]} banks)')
            continue
        open_n = it['failing'] + it['interimAccepted']
        if open_n:
            still.append(f'{where} {it["class"]} ({open_n} slots in {it["banks"]} banks)')
        if it['waived']:
            ids = sorted(w['id'] for w in spec['waivers'] if applied_w[w['id']] and it['range'] in w['ranges'])
            waived.append(f'{where} {it["class"]} ({it["waived"]} slots, waiver {"/".join(ids)})')
    tail = (' | permanent waivers: ' + '; '.join(waived)) if waived else ''
    if exit_code != EXIT_PASS:
        parts = []
        if still:
            parts.append('still legacy or stock: ' + '; '.join(still))
        if unknown:
            parts.append('uncertified bytes: ' + '; '.join(unknown))
        return f'COVERAGE RED ({spec["unit"]}): ' + ' | '.join(parts) + tail
    if still:
        who = ', '.join(f'{c["id"]} {c["date"]}' for c in used_interim)
        return f'COVERAGE INTERIM ({spec["unit"]}, author interim acceptance {who}): still legacy or stock: ' + '; '.join(still) + tail
    if waived:
        return f'COVERAGE: complete ({spec["unit"]}; permanent waivers: ' + '; '.join(waived) + ')'
    return 'COVERAGE: complete'


def refused_report(message, manifest_path=None, game=None, bundle=None):
    first = 'COVERAGE REFUSED: ' + ' '.join(str(message).split())
    mp = Path(manifest_path) if manifest_path else None
    try:
        msha = text_sha(mp.read_bytes()) if mp and mp.is_file() else None
    except OSError:
        msha = None
    return {'schema': REPORT_SCHEMA, 'generatedAt': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
            'verdict': 'REFUSED', 'exitCode': EXIT_REFUSED, 'firstLine': first, 'error': str(message),
            'manifest': {'path': str(mp) if mp else None, 'sha256': msha},
            'inputs': {'game': str(game) if game else None, 'bundle': str(bundle) if bundle else None}}


def run(manifest_path, game, bundle=None, overrides=None, repo=REPO):
    """evaluate() with every failure turned into a REFUSED report (fail closed)."""
    try:
        if overrides is None:
            overrides = bundle_overrides(game, bundle) if bundle else ()
        return evaluate(manifest_path, game, overrides, repo, bundle)
    except GateError as e:
        return refused_report(e, manifest_path, game, bundle)
    except (OSError, KeyError, TypeError, ValueError, AttributeError, IndexError) as e:
        return refused_report(f'{type(e).__name__}: {e}', manifest_path, game, bundle)


# ----------------------------------------------------------------------------- rendering

def _md(v):
    return '' if v is None else str(v).replace('|', '/').replace('\n', ' ')


def _shown(path):
    """Repo-relative form of a path for documents (never an absolute personal path)."""
    try:
        rel = os.path.relpath(Path(path).resolve(), REPO)
    except ValueError:
        return Path(path).name
    return Path(path).name if rel.startswith('..') else rel.replace('\\', '/')


def render_markdown(manifest_path, report):
    """COVERAGE.md: generated from the manifest and one gate report; never edited by hand. It holds no
    timestamp and no machine path, so it changes only when the manifest or the resolved art changes."""
    m = load_json(Path(manifest_path).read_bytes(), 'manifest')
    spec = validate_manifest(m)
    out = [f'# {spec["displayName"]} art coverage', '',
           f'Generated by `tools/art_coverage/coverage_gate.py` from `{_shown(manifest_path)}` '
           f'(sha256 {report["manifest"]["sha256"]}) and the {report.get("mode", "?")} bytes of the game folder'
           + (f' (resolutionSha256 {report["resolutionSha256"]})' if report.get('resolutionSha256') else '')
           + '. Do not edit: change the manifest and re-render.', '',
           '```', report['firstLine'], '```', '',
           f'Verdict: **{report["verdict"]}** (exit {report["exitCode"]}). ' + report.get('decision', ''), '']
    if report['verdict'] == 'REFUSED':
        return '\n'.join(out + ['Refused: ' + report.get('error', ''), ''])
    t = report['totals']
    out += ['## Totals (required ranges, drawn banks; slots = bank x slot)', '',
            '| Scope | Slots | Current | Legacy | Stock | Unknown | Waived | Interim accepted | Un-waived legacy | Un-waived stock | Failing |',
            '|---|---|---|---|---|---|---|---|---|---|---|']
    for sc in ('all', 'overlays', 'base', 'extra'):
        x = t[sc]
        out.append(f'| {sc} | {x["slots"]} | {x["current"]} | {x["legacy"]} | {x["stock"]} | {x["unknown"]} | '
                   f'{sum(x["waived"].values())} | {sum(x["interimAccepted"].values())} | {x["unwaived"]["legacy"]} | '
                   f'{x["unwaived"]["stock"]} | {x["failingTotal"]} |')
    agg = {}
    for b in report['banks']:
        if not b['drawn']:
            continue
        for r in b['ranges']:
            g = agg.setdefault(r['name'], Counter())
            for c in CLASSES:
                g[c] += r['slots'][c]
            for k in ('waived', 'interimAccepted', 'failing'):
                g[k] += sum(r['slots'][k].values())
            g['banks'] += 1
    out += ['', '## Ranges', '',
            '| Range | Slots | Reach | Required | Action | Approval | Appearance | Export receipt | Resolved (all drawn banks) | Status |',
            '|---|---|---|---|---|---|---|---|---|---|']
    for r in spec['ranges'] + [x for e in spec['extraBanks'] for x in e['ranges']]:
        g = agg.get(r['name'], Counter())
        res = ', '.join(f'{c} {g[c]}' for c in CLASSES if g[c]) or 'no drawn bank'
        if not r['required']:
            status = 'not required (reach evidence: ' + _md(', '.join(_refs(r['reachEvidence']))) + ')'
        elif g['failing']:
            status = f'RED ({g["failing"]} failing)'
        elif g['interimAccepted']:
            status = f'interim accepted ({g["interimAccepted"]})'
        elif g['waived']:
            status = f'waived ({g["waived"]})'
        else:
            status = 'current'
        ap = r['approval']
        out.append(f'| {_md(r["name"])} | {r["lo"]}-{r["hi"]} | {r["reach"]} | {"yes" if r["required"] else "no"} | '
                   f'{_md(r["action"])} | {_md(ap["round"] + " (" + ap["ref"] + ")") if ap else ""} | '
                   f'{_md(r["appearanceVersion"])} | {_md(r["exportReceipt"])} | {res} | {status} |')
    for title, rows, applied in (('Permanent waivers', spec['waivers'], report['waiversApplied']),
                                 ('Interim author acceptances', spec['interim'], report['interimAcceptancesApplied'])):
        out += ['', f'## {title}', '']
        if title.startswith('Interim'):
            out += ['An interim acceptance lets an install proceed while the listed ranges are still legacy or stock; '
                    'the notice line keeps listing them. It is not a waiver.', '']
        if rows:
            out += ['| Id | Ranges | Banks | Classes | Date | Author quote | Source | Slots covered |', '|---|---|---|---|---|---|---|---|']
            for w in rows:
                out.append(f'| {_md(w["id"])} | {_md(", ".join(w["ranges"]))} | {"all" if w["banks"] is None else _md(", ".join(sorted(w["banks"])))} | '
                           f'{", ".join(w["classes"])} | {w["date"]} | "{_md(w["quote"])}" | {_md(w["ref"])} | '
                           f'{applied.get(w["id"], 0)} |')
        else:
            out.append('None.')
    out += ['', '## Provenance sources (bytes and the ranges they supply, not page numbers)', '',
            '| Id | Class | Appearance | Receipt / pages | Hashes | Supplies | Why (ref) |', '|---|---|---|---|---|---|---|']
    for s in report['provenanceSources']:
        where = (f'{s["receipt"]} (sha256 {s["receiptSha256"][:16]}...)' if s.get('receipt') else 'cited page list')
        sup = s.get('supplies')
        sup_t = (', '.join(sup['ranges']) + ('' if sup['banks'] == '*' else ' (banks ' + ', '.join(sup['banks']) + ')')) if sup else ''
        out.append(f'| {_md(s["id"])} | {s["class"]} | {_md(s["appearanceVersion"])} | {_md(where)} | {s["hashes"]} | '
                   f'{_md(sup_t)} | {_md(s["ref"])} |')
    out += ['', '## Banks', '', '| Bank | Kind | Drawn | Pages (class) | Unreferenced pages | Current | Legacy | Stock | Unknown |',
            '|---|---|---|---|---|---|---|---|---|']
    for b in report['banks']:
        tot = Counter()
        for r in b['ranges']:
            if r['required']:
                for c in CLASSES:
                    tot[c] += r['slots'][c]
        pages = ', '.join(f'{p["name"]} {p["class"]}{" (" + "/".join(p["sources"]) + ")" if p["sources"] else ""}'
                          for p in b['pages']) or 'absent'
        out.append(f'| {_md(b["bank"])} | {b["kind"]} | {"yes" if b["drawn"] else "no"} | {_md(pages)} | '
                   f'{_md(", ".join(b["unreferencedPages"]))} | {tot["current"]} | {tot["legacy"]} | {tot["stock"]} | {tot["unknown"]} |')
    out += ['', '## Gaps (known unknowns)', '']
    out += [f'- {_md(g if isinstance(g, str) else json.dumps(g, ensure_ascii=False))}' for g in spec['gaps']] or ['None recorded.']
    rc = report.get('refCheck') or {}
    out += ['', f'Citations checked: {rc.get("checked", 0)}, of which load-bearing (must hold or the gate refuses): '
                f'{rc.get("loadBearing", 0)}; not found here: {len(rc.get("unresolved", []))}; past end of file: '
                f'{len(rc.get("beyondEndOfFile", []))}; local context only (~/, not read): {len(rc.get("localContext", []))}.', '']
    text = '\n'.join(out)
    return text.replace('\u2014', '-').replace('\u2013', '-')   # no em/en dashes in generated docs


# ----------------------------------------------------------------------------- installer integration

def parse_registry(data, label):
    doc = load_json(data, str(label))
    if not isinstance(doc, dict) or doc.get('schema') != REGISTRY_SCHEMA or not isinstance(doc.get('manifests'), list):
        raise GateError(f'not a {REGISTRY_SCHEMA} registry')
    for i, e in enumerate(doc['manifests']):
        _need(e, 'manifest', f'registry[{i}]', str)
        norm_rel(_need(e, 'installRoot', f'registry[{i}]', str))
    return doc['manifests']


def load_registry(repo=REPO, registry=None):
    path = Path(registry) if registry else Path(repo) / GATE_DIR / 'registry.json'
    return parse_registry(path.read_bytes(), path)


def touched(entries, targets):
    """Registry entries whose installRoot (case-insensitive) contains at least one planned target."""
    keys = [key(t) for t in targets]
    return [e for e in entries if any(under(key(e['installRoot']), t) for t in keys)]


def _git_dirty(repo, paths, ignored=False):
    """git status --porcelain of paths ('' = committed and clean); with ignored, ignored files count too."""
    try:
        p = subprocess.run(['git', '-C', str(repo), 'status', '--porcelain'] + (['--ignored'] if ignored else [])
                           + ['--'] + list(paths), capture_output=True, text=True, encoding='utf-8', errors='replace')
    except OSError as e:
        raise GateError(f'git is not available to prove the gate runs from committed files ({e})') from None
    if p.returncode != 0:
        return 'git status failed: ' + p.stderr.strip()
    return p.stdout.strip()


def _git_head(repo, path):
    try:
        p = subprocess.run(['git', '-C', str(repo), 'log', '-1', '--format=%H', '--', path],
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
    except OSError:
        return None
    return p.stdout.strip() or None


def red_hint(ctx, game, overrides, report):
    """RU-4: the second line of an installer refusal: whose RED it is and the two ways out."""
    same = None
    if overrides:
        try:
            same = evaluate_view(ctx, game, ())['resolutionSha256'] == report['resolutionSha256']
        except GateError:
            same = False
    head = ('This install changes no resolved slot of this unit: the art already installed is RED, not this bundle.'
            if same else 'The candidate (installed art plus this bundle) is RED.' if overrides else 'The installed art is RED.')
    tail = (' To proceed: register the export that replaces the listed ranges (its page hashes and the ranges it '
            'supplies, with their approvals; tools/art_coverage/README.md "Registering a new export"), or record the '
            'author\'s interim acceptance of exactly the listed ranges (verbatim quote, date, path:line) in the manifest; '
            'then commit the manifest.')
    if report['totals']['all']['failing']['unknown']:
        tail += ' Uncertified bytes are fixed only by registering them; no waiver or acceptance covers them.'
    return head + tail


def installer_check(repo, game, targets, overrides, phase, registry=None, require_committed=True,
                    report_dir=None, expect=None, format_context=None):
    """Called by tools/abi/install_abi_migration.py. Runs the gate for each registered unit whose
    installRoot a planned target falls under; returns [] when no target touches a registered root.
    Raises GateError (the installer refuses) when the gate code or registry is uncommitted (any install:
    this module decides whether the gate runs), the registry is unreadable, a target is a Win32 alias of
    a registered root, or an I/O step fails. A registered manifest that is missing, uncommitted, for
    another root or relying on uncommitted evidence is a REFUSED record. With expect (the under-lock
    records) the installed bytes are read back against the context certified under the lock."""
    if format_context is not None:
        _require_format_context(format_context)
    try:
        return _installer_check(Path(repo), Path(game), list(targets), overrides, phase, registry,
                                require_committed, report_dir, expect, format_context)
    except OSError as e:
        raise GateError(f'art coverage gate I/O error ({phase}): {e}') from None


def _installer_check(repo, game, targets, overrides, phase, registry, require_committed, report_dir, expect, format_context):
    readback = expect is not None
    gate_commit = reg_sha = None
    if readback:
        entries = [x['entry'] for x in expect]
        if expect:
            gate_commit, reg_sha = expect[0].get('gateCommit'), expect[0].get('registrySha256')
    else:
        if require_committed:     # FP-3/RU-2: before the registry is trusted, for every install
            dirty = _git_dirty(repo, [GATE_DIR])
            if dirty:
                raise GateError(f'{GATE_DIR} (gate code or registry.json) has uncommitted changes; every install through '
                                'the shared installer runs it, so install only from committed tools:\n' + dirty)
            gate_commit = _git_head(repo, GATE_DIR)
        reg_path = Path(registry) if registry else repo / GATE_DIR / 'registry.json'
        try:
            reg_bytes = reg_path.read_bytes() if format_context is None else format_context.registry()
            entries = parse_registry(reg_bytes, reg_path)
        except (OSError, GateError) as e:
            raise GateError(f'art coverage registry unreadable ({reg_path}): {e}') from None
        reg_sha = text_sha(reg_bytes)
    roots = [e['installRoot'] for e in entries]
    for t in targets:
        check_alias(game, t, roots)
    hit = entries if readback else touched(entries, targets)
    results = []
    for e in hit:
        prior = next((x for x in expect if x['entry'] is e), None) if readback else None
        mpath = resolve_path(repo, e['manifest'])
        ctx, report = None, None
        try:
            if readback:
                ctx = prior.get('_ctx')
                if ctx is None:
                    raise GateError('no certified candidate to read back against')
            else:
                if not mpath.is_file():
                    raise GateError(f'coverage manifest {e["manifest"]} for {e["installRoot"]} is missing; installs '
                                    'under that root are refused until it exists')
                ctx = (prepare(mpath, repo, game, manifest_bytes=mpath.read_bytes()) if format_context is None
                       else format_context.prepare(mpath, repo, game))
                if key(ctx['spec']['installRoot']) != key(e['installRoot']):
                    raise GateError(f'{e["manifest"]} is for {ctx["spec"]["installRoot"]}, the registry says {e["installRoot"]}')
                if require_committed:
                    rel = os.path.relpath(mpath, repo).replace('\\', '/')
                    if rel.startswith('..'):
                        raise GateError(f'{mpath} is outside the repository; the gate runs only on a committed manifest')
                    dirty = _git_dirty(repo, [rel])
                    if dirty:
                        raise GateError('the coverage manifest has uncommitted changes (install only from a committed '
                                        'manifest):\n' + dirty)
                    files = [f for f in ctx['refCheck']['repoFiles'] if f != rel]
                    dirty = _git_dirty(repo, files, ignored=True) if files else ''
                    if dirty:
                        raise GateError('evidence the manifest relies on (load-bearing citations) is not committed, or '
                                        'is git-ignored:\n' + dirty)
            report = evaluate_view(ctx, game, () if readback else overrides, format_context=format_context)
        except GateError as err:
            report = refused_report(err, mpath, game)
        except (KeyError, TypeError, ValueError, AttributeError, IndexError) as err:
            report = refused_report(f'{type(err).__name__}: {err}', mpath, game)
        if readback and report['exitCode'] != EXIT_REFUSED:
            if prior['resolutionSha256'] != report.get('resolutionSha256'):
                report = dict(report, verdict='REFUSED', exitCode=EXIT_REFUSED,
                              firstLine='COVERAGE REFUSED: installed bytes resolve differently from the certified candidate '
                                        f'({e["manifest"]}); the bundle overlay model or the written files are wrong',
                              certifiedCandidate=prior['resolutionSha256'])
            try:     # RU-3: a later edit of the manifest is recorded, never a reason to undo a certified install
                report['manifestChangedSinceLock'] = text_sha(mpath.read_bytes()) != ctx['sha256']
            except OSError:
                report['manifestChangedSinceLock'] = True
        hint = ((red_hint(ctx, game, overrides, report) if format_context is None else format_context.hint(report))
                if (not readback and report['exitCode'] == EXIT_RED) else None)
        rec = {'unit': e.get('unit') or report.get('manifest', {}).get('unit'), 'manifest': e['manifest'],
               'installRoot': e['installRoot'], 'phase': phase, 'exit': report['exitCode'], 'verdict': report['verdict'],
               'firstLine': report['firstLine'], 'hint': hint, 'manifestSha256': report.get('manifest', {}).get('sha256'),
               'resolutionSha256': report.get('resolutionSha256'), 'totals': (report.get('totals') or {}).get('all'),
               'registrySha256': reg_sha, 'gateCommit': gate_commit,
               'manifestChangedSinceLock': report.get('manifestChangedSinceLock'),
               'report': report, '_ctx': ctx, 'entry': e}
        if report_dir is not None:
            slug = re.sub(r'[^A-Za-z0-9]+', '-', str(rec['unit'] or e['installRoot'])).strip('-')
            path = Path(report_dir) / f'art-coverage-{phase}-{slug}.json'
            path.parent.mkdir(parents=True, exist_ok=True)
            data = (json.dumps(report, indent=1, ensure_ascii=False) + '\n').encode('utf-8')
            path.write_bytes(data)
            rec['reportPath'], rec['reportSha256'] = str(path), sha_bytes(data)
        results.append(rec)
    return results


def receipt_summary(*phases):
    """Compact records for the install receipt (full reports are written next to the backup)."""
    return [{k: v for k, v in r.items() if k not in ('report', '_ctx', 'entry')} for results in phases for r in (results or [])]


# ----------------------------------------------------------------------------- CLI

def _inside(path, folder):
    try:
        return os.path.normcase(os.path.abspath(path)).startswith(os.path.normcase(os.path.abspath(folder)) + os.sep)
    except (TypeError, ValueError):
        return False


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ['--fingerprint']:
        for p in argv[1:]:
            print(json.dumps(dict(png_fingerprint(p), file=Path(p).name, fileSha256=sha_bytes(Path(p).read_bytes()))))
        return EXIT_PASS
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--manifest', required=True, help='coverage manifest, e.g. art/vanguard/COVERAGE.json')
    ap.add_argument('--game', required=True, help='game folder (read only)')
    ap.add_argument('--bundle', help='install bundle (new-files.json / *.receipt.json) laid over the installed tree')
    ap.add_argument('--out', required=True, help='report JSON path (outside the game folder)')
    ap.add_argument('--render', help='also write the human document (COVERAGE.md) generated from manifest + report')
    ap.add_argument('--repo', default=str(REPO), help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    for p in (a.out, a.render):
        if p and _inside(p, a.game):
            print(f'COVERAGE REFUSED: {p} is inside the game folder; the gate never writes there')
            return EXIT_REFUSED
    report = run(a.manifest, a.game, bundle=a.bundle, repo=a.repo)
    print(report['firstLine'])
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes((json.dumps(report, indent=1, ensure_ascii=False) + '\n').encode('utf-8'))
    if report['exitCode'] != EXIT_REFUSED:
        t = report['totals']
        for sc in ('all', 'overlays', 'base', 'extra'):
            x = t[sc]
            print(f'{sc:9s} slots {x["slots"]:6d}  current {x["current"]:6d}  legacy {x["legacy"]:6d} (waived '
                  f'{x["waived"]["legacy"]}, interim {x["interimAccepted"]["legacy"]}, un-waived {x["unwaived"]["legacy"]})  '
                  f'stock {x["stock"]:5d} (un-waived {x["unwaived"]["stock"]})  unknown {x["unknown"]}  failing {x["failingTotal"]}')
    if a.render:
        try:
            text = render_markdown(a.manifest, report)
        except GateError as e:
            text = '# Art coverage\n\nCOVERAGE REFUSED: ' + str(e) + '\n'
        rp = Path(a.render)
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_bytes(text.encode('utf-8'))
    print(f'report: {out}' + (f'; rendered: {a.render}' if a.render else ''))
    return report['exitCode']


if __name__ == '__main__':
    sys.exit(main())
