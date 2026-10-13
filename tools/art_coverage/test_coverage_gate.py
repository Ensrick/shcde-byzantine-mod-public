"""Tests for tools/art_coverage/coverage_gate.py and its hook in tools/abi/install_abi_migration.py.

    py -3 -m unittest tools/art_coverage/test_coverage_gate.py -v      (from the repository root)

Synthetic fixtures (tiny PNG pages and frames.tsv banks) are written under
_work/art_coverage_tests/run-<stamp>-<pid>/ (git-ignored), or under $ART_COVERAGE_TEST_ROOT, and are
LEFT there: nothing in these tests deletes a directory. The installer is exercised only through
--dry-run on a fixture game and through its hook functions; no install is performed, no lock is taken.
The parity tests read the installed game (never write) and are skipped when the folder is absent.
Tests named after a review finding (FP-n, RU-n, EV-n: the 2026-10-13 adversarial review) reproduce it.
"""
import contextlib, ctypes, datetime, functools, hashlib, inspect, io, json, os, re, struct, subprocess, sys, unittest, zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / 'tools' / 'abi'))
import coverage_gate as cg  # noqa: E402

GAME = Path(os.environ.get('ART_COVERAGE_GAME') or
            'C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
PARITY_MANIFEST = HERE / 'testdata' / 'vanguard_installed_parity.json'
REAL_MANIFEST = REPO / 'art' / 'vanguard' / 'COVERAGE.json'
ROOT = 'BepInEx/plugins/ByzantineUnits/units/Vanguard'
OVERLAYS = ['paint_a', 'triangular/paint_a']
RUN = Path(os.environ.get('ART_COVERAGE_TEST_ROOT') or REPO / '_work' / 'art_coverage_tests') / \
    f'run-{datetime.datetime.now():%Y%m%d-%H%M%S}-{os.getpid()}'
sha = lambda b: hashlib.sha256(b).hexdigest().upper()


def _chunk(kind, data):
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xFFFFFFFF)


def png(w, h, tag):
    """A small valid PNG whose bytes are unique per tag."""
    raw = b''.join(b'\x00' + bytes([tag % 251, 7, 9, 255]) * w for _ in range(h))
    return (b'\x89PNG\r\n\x1a\n' + _chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) +
            _chunk(b'tEXt', b'tag\x00' + str(tag).encode()) + _chunk(b'IDAT', zlib.compress(raw)) + _chunk(b'IEND', b''))


def resave(data):
    """The same scanlines, re-compressed at another level and without the tEXt chunk: new bytes, same pixels."""
    i, ihdr, idat = 8, None, b''
    while i < len(data):
        n = struct.unpack('>I', data[i:i + 4])[0]
        kind, body = data[i + 4:i + 8], data[i + 8:i + 8 + n]
        ihdr = body if kind == b'IHDR' else ihdr
        idat += body if kind == b'IDAT' else b''
        i += 12 + n
    return (b'\x89PNG\r\n\x1a\n' + _chunk(b'IHDR', ihdr) + _chunk(b'IDAT', zlib.compress(zlib.decompress(idat), 1)) +
            _chunk(b'IEND', b''))


def N(lo, hi, page):
    return [(s, 0, page) for s in range(lo, hi + 1)]


def A(lo, hi, page):
    return [(s, 1, page) for s in range(lo, hi + 1)]


# Default layout (slots 0-15): walk 0-3 current everywhere; climb 4-7 and fall 8-11 exist only on the base
# bank's legacy page, so overlays draw them through the loader fill; relaxed 12-15 legacy but unreachable.
BASE = {'pages': ['L', 'C'], 'frames': N(0, 3, 1) + A(0, 3, 1) + N(4, 15, 0) + A(4, 5, 0)}
OV = {'pages': ['C'], 'frames': N(0, 3, 0) + A(0, 3, 0)}
FULL = {'pages': ['C', 'C'], 'frames': N(0, 3, 0) + A(0, 3, 0) + N(4, 15, 1)}
RANGES = [('walk', 0, 3, 'native', True), ('climb', 4, 7, 'native', True), ('fall', 8, 11, 'native', True),
          ('relaxed', 12, 15, 'private-relaxed', False)]
ALL_RANGES = [r[0] for r in RANGES]
QUOTE = 'fixture quote, verbatim'


def range_rows(ranges=RANGES):
    return [{'name': n, 'lo': lo, 'hi': hi, 'reach': reach, 'required': req, 'action': n,
             'approval': {'round': 'fixture', 'ref': './cite/why.md:4'}, 'appearanceVersion': 'R-fixture',
             'exportReceipt': None, 'reachEvidence': None if req else ['./cite/loader.cs:12']}
            for n, lo, hi, reach, req in ranges]


def cover(cid, ranges, classes=('legacy',), banks='*', ref='./cite/chat.txt:3', quote=QUOTE):
    return {'id': cid, 'ranges': [{'range': n, 'lo': lo, 'hi': hi} for n, lo, hi in ranges], 'banks': banks,
            'classes': list(classes), 'quote': quote, 'date': '2026-10-13', 'ref': ref}


def current_source(sid, pages=None, receipt=None, supplies=ALL_RANGES, appearance='R-fixture', ref='./cite/why.md:1'):
    s = {'id': sid, 'class': 'current', 'appearanceVersion': appearance, 'ref': ref}
    if receipt is not None:
        s.update({'receipt': receipt[0], 'receiptSha256': receipt[1], 'filesField': 'installedFiles'})
    if pages is not None:
        s['pages'] = pages
    s['supplies'] = {'ranges': list(supplies), 'banks': '*', 'ref': './cite/why.md:2'}
    return s


class Fx:
    """One synthetic game folder plus receipt, citation files and coverage manifest. Nothing is ever deleted."""

    def __init__(self, name, base=BASE, overlays=None, overlay_names=OVERLAYS, max_slot=15):
        self.dir = RUN / name
        self.dir.mkdir(parents=True, exist_ok=False)
        self.game = self.dir / 'game'
        (self.game / 'BepInEx' / 'plugins').mkdir(parents=True)
        self.max_slot, self.tag, self.receipt_rows, self.legacy, self.overlay_names = max_slot, 0, [], [], overlay_names
        cite = self.dir / 'cite'
        cite.mkdir()
        (cite / 'loader.cs').write_bytes(''.join(f'// loader line {i}\n' for i in range(1, 31)).encode())
        (cite / 'why.md').write_bytes(''.join(f'why line {i}\n' for i in range(1, 11)).encode())
        (cite / 'chat.txt').write_bytes(f'line 1\nline 2\nauthor: {QUOTE}\nline 4\n'.encode())
        (cite / 'legacy.json').write_bytes(b'{\n "a": 1\n}\n')
        (cite / 'export_receipt.json').write_bytes(b'{\n "a": 1\n}\n')
        self.bank('body_skirmisher', base)
        for o in overlay_names:
            self.bank(f'shields/{o}/body_skirmisher', (overlays or {}).get(o, OV))

    def page_bytes(self, w=16, h=16):
        self.tag += 1
        return png(w, h, self.tag), png(w, h, self.tag + 100000)

    def write_bank(self, folder, spec, target_rel, register=True):
        """Write one bank into folder; returns [(file name, bytes)] and registers page classes."""
        folder.mkdir(parents=True, exist_ok=True)
        files, pages = [], []
        for i, kind in enumerate(spec['pages']):
            c, m = self.page_bytes()
            files += [(f'page{i}.png', c), (f'page{i}_m.png', m)]
            pages.append({'name': f'page{i}.png', 'mask': f'page{i}_m.png', 'width': 16, 'height': 16,
                          'sha256': sha(c), 'maskSha256': sha(m)})
            if kind in ('C', 'M') and register:
                self.receipt_rows.append({'target': f'{ROOT}/{target_rel}/page{i}.png', 'sha256': sha(c)})
                if kind == 'C':
                    self.receipt_rows.append({'target': f'{ROOT}/{target_rel}/page{i}_m.png', 'sha256': sha(m)})
            elif kind == 'L':
                self.legacy.append((sha(c), folder / f'page{i}.png'))
        lines = [cg.FRAMES_HEADER] + [f'{s}\t{a}\t{p}\t0\t0\t2\t2\t0.5\t0.1\t64' for s, a, p in spec['frames']]
        tsv = ('\n'.join(lines) + '\n').encode('utf-8')
        manifest = {'schema': cg.ATLAS_SCHEMA, 'unit': 'Vanguard', 'file': 'body_skirmisher',
                    'frames': len(spec['frames']), 'normal': sum(1 for f in spec['frames'] if not f[1]),
                    'alternate': sum(1 for f in spec['frames'] if f[1]), 'pages': pages, 'framesSha256': sha(tsv)}
        files += [('frames.tsv', tsv), ('manifest.json', json.dumps(manifest, indent=1).encode('utf-8'))]
        for name, data in files:
            (folder / name).write_bytes(data)
        return files

    def bank(self, rel, spec):
        return self.write_bank(self.game / ROOT / rel, spec, rel)

    def legacy_pages(self, fingerprints=True):
        out = []
        for h, path in self.legacy:
            p = {'sha256': h, 'ref': './cite/legacy.json:1'}
            if fingerprints and path.is_file() and sha(path.read_bytes()) == h:
                fp = cg.png_fingerprint(path)
                p['pixelFingerprint'] = {k: fp[k] for k in ('scheme', 'ihdr', 'prefixSha256', 'sha256')}
            out.append(p)
        return out or [{'sha256': '0' * 64, 'ref': './cite/legacy.json:1'}]

    def manifest(self, name='coverage.json', ranges=None, waivers=(), interim=(), extra_sources=(), supplies=ALL_RANGES,
                 fingerprints=True, **edits):
        receipt = self.dir / 'receipt.json'
        receipt.write_bytes(json.dumps({'installedFiles': self.receipt_rows}, indent=1).encode('utf-8'))
        m = {'schema': cg.SCHEMA, 'unit': 'fixture:vanguard', 'installRoot': ROOT, 'maxSlot': self.max_slot,
             'banks': {'file': 'body_skirmisher', 'atlasUnit': 'Vanguard', 'base': 'body_skirmisher',
                       'fill': 'base-into-null-overlay-slots', 'evidence': ['./cite/loader.cs:1'],
                       'baseDrawn': {'value': True, 'evidence': './cite/loader.cs:2'},
                       'overlayRoot': 'shields', 'overlays': list(self.overlay_names),
                       'expectedOverlayCount': len(self.overlay_names)},
             'provenance': {'sources': [
                 current_source('fixture-install', receipt=('./receipt.json', sha(receipt.read_bytes())), supplies=supplies),
                 {'id': 'fixture-legacy', 'class': 'legacy', 'appearanceVersion': 'look-2', 'ref': './cite/why.md:3',
                  'pages': self.legacy_pages(fingerprints)}] + list(extra_sources)},
             'ranges': range_rows(ranges or RANGES), 'waivers': list(waivers), 'interimAcceptances': list(interim),
             'gaps': ['fixture']}
        for k, v in edits.items():
            m[k] = v
        path = self.dir / name
        path.write_bytes(json.dumps(m, indent=1).encode('utf-8'))
        return path

    def run(self, manifest, **kw):
        return cg.run(manifest, self.game, repo=REPO, **kw)

    def bundle(self, name, banks, case=None, drop_replaces=False):
        """An install bundle (new-files.json) writing the given banks; case() may re-case target paths.
        Returns (bundle dir, extra current-source dict registering the new pages for every range)."""
        bdir = self.dir / name
        before = list(self.receipt_rows)
        rows = []
        for rel, spec in banks.items():
            files = self.write_bank(bdir / 'src' / rel, spec, rel)
            for fname, data in files:
                target = f'{ROOT}/{rel}/{fname}'
                row = {'target': case(target) if case else target, 'source': f'src/{rel}/{fname}', 'sha256': sha(data),
                       'sourceCommit': 'fixture', 'version': 'fixture'}
                existing = self.game / target
                if existing.exists() and not drop_replaces:
                    row['replaces'] = sha(existing.read_bytes())
                rows.append(row)
        (bdir / 'new-files.json').write_bytes(json.dumps(rows, indent=1).encode('utf-8'))
        new = [r for r in self.receipt_rows if r not in before]
        self.receipt_rows = before         # the new pages are NOT in the installed receipt; register them explicitly
        pages = [{'sha256': r['sha256'], 'maskSha256': next(x['sha256'] for x in new if x['target'] == r['target'][:-4] + '_m.png'),
                  'ref': './cite/export_receipt.json:1'} for r in new if not r['target'].endswith('_m.png')]
        return bdir, current_source(name + '-export', pages=pages, ref='./cite/export_receipt.json:2')


def bank(report, name):
    return next(b for b in report['banks'] if b['bank'] == name)


def rng(report, bank_name, range_name):
    return next(r for r in bank(report, bank_name)['ranges'] if r['name'] == range_name)


def edit_json(path, fn, **dump):
    d = json.loads(path.read_bytes().decode('utf-8'))
    fn(d)
    path.write_bytes(json.dumps(d, indent=1, **dump).encode('utf-8'))


def edit_frames(fx, rel, row, col, value):
    """Set one frames.tsv cell of a bank and re-bind framesSha256 (the loader's own hash check passes)."""
    folder = fx.game / ROOT / rel
    lines = (folder / 'frames.tsv').read_bytes().decode('utf-8').split('\n')
    cells = lines[row].split('\t')
    cells[col] = value
    lines[row] = '\t'.join(cells)
    tsv = '\n'.join(lines).encode('utf-8')
    (folder / 'frames.tsv').write_bytes(tsv)
    edit_json(folder / 'manifest.json', lambda d: d.__setitem__('framesSha256', sha(tsv)))


class GateTests(unittest.TestCase):

    def test_legacy_fill_detected_for_normal_and_alternate_requests(self):
        fx = Fx('legacy_fill')
        r = fx.run(fx.manifest())
        self.assertEqual(r['exitCode'], cg.EXIT_RED, r['firstLine'])
        for o in OVERLAYS:
            climb = rng(r, o, 'climb')
            self.assertEqual(climb['normal'], {'current': 0, 'legacy': 4, 'stock': 0, 'unknown': 0})
            self.assertEqual(climb['alternate'], {'current': 0, 'legacy': 4, 'stock': 0, 'unknown': 0})
            self.assertEqual(climb['filledFromBase'], 4)
            self.assertEqual(climb['resolvedSources'], {'fixture-legacy': 4})
            self.assertEqual(rng(r, o, 'walk')['normal']['current'], 4)
        t = r['totals']['overlays']
        self.assertEqual((t['legacy'], t['current'], t['failing']['legacy']), (16, 8, 16))
        self.assertEqual(r['totalsByRequest']['overlays']['normal'].get('legacy'), 16)
        self.assertEqual(r['totalsByRequest']['overlays']['alternate'].get('legacy'), 16)
        self.assertEqual(r['totals']['all']['legacy'], 24)          # base bank is drawn too (baseDrawn true)
        self.assertTrue(r['firstLine'].startswith('COVERAGE RED'))
        self.assertIn('climb 4-7 legacy', r['firstLine'])
        self.assertIn('fall 8-11 legacy', r['firstLine'])
        self.assertNotIn('relaxed', r['firstLine'])                # unreachable with evidence: not listed
        self.assertEqual(r['unrequiredTotals']['overlays']['legacy'], 8)

    def test_alternate_precedence(self):
        # paint_a: slot 4 has its own current NORMAL but no alternate; the base has a legacy alternate at 4,
        # which the fill copies in, so an alternate request draws legacy art (Alternate[s] ?? Normal[s]).
        # Slot 6 has its own current ALTERNATE only: normal requests draw the filled legacy normal.
        ov = {'pages': ['C'], 'frames': N(0, 4, 0) + A(0, 3, 0) + [(6, 1, 0)]}
        fx = Fx('alt_precedence', overlays={'paint_a': ov})
        r = fx.run(fx.manifest())
        climb = rng(r, 'paint_a', 'climb')
        self.assertEqual(climb['normal'], {'current': 1, 'legacy': 3, 'stock': 0, 'unknown': 0})
        self.assertEqual(climb['alternate'], {'current': 1, 'legacy': 3, 'stock': 0, 'unknown': 0})
        self.assertEqual(climb['slots']['legacy'], 4)               # each slot takes its worse request
        self.assertEqual(climb['slots']['current'], 0)
        # without a base alternate, the overlay's own normal answers the alternate request
        base = {'pages': ['L', 'C'], 'frames': N(0, 3, 1) + A(0, 3, 1) + N(4, 15, 0)}
        fx2 = Fx('alt_precedence_no_base_alt', base=base, overlays={'paint_a': ov})
        climb2 = rng(fx2.run(fx2.manifest()), 'paint_a', 'climb')
        self.assertEqual(climb2['alternate'], {'current': 2, 'legacy': 2, 'stock': 0, 'unknown': 0})

    def test_waiver_applies_only_to_its_exact_range_banks_and_class(self):
        fx = Fx('waiver')
        r = fx.run(fx.manifest(waivers=[cover('W1', [('fall', 8, 11)])]))
        self.assertEqual(r['exitCode'], cg.EXIT_RED)
        self.assertEqual(r['totals']['all']['waived']['legacy'], 12)
        self.assertEqual(r['totals']['all']['failing']['legacy'], 12)
        self.assertEqual(r['waiversApplied'], {'W1': 12})
        self.assertIn('climb 4-7 legacy', r['firstLine'].split('|')[0])
        self.assertIn('permanent waivers: fall 8-11 legacy', r['firstLine'])
        bad = fx.run(fx.manifest('bad.json', waivers=[cover('W2', [('fall', 8, 12)])]))
        self.assertEqual(bad['exitCode'], cg.EXIT_REFUSED)
        self.assertIn('exact manifest range', bad['firstLine'])
        part = fx.run(fx.manifest('part.json', waivers=[cover('W3', [('climb', 4, 7), ('fall', 8, 11)], banks=['paint_a'])]))
        self.assertEqual(part['totals']['all']['waived']['legacy'], 8)
        self.assertEqual(part['totals']['all']['failing']['legacy'], 16)
        st = Fx('waiver_stock', base={'pages': ['C'], 'frames': N(0, 7, 0) + A(0, 3, 0) + N(12, 15, 0)})
        rs = st.run(st.manifest(waivers=[cover('W4', [('fall', 8, 11)])]))
        self.assertEqual(rs['totals']['all']['failing']['stock'], 12)
        rs2 = st.run(st.manifest('stockwaiver.json', waivers=[cover('W5', [('fall', 8, 11)], classes=['stock'])]))
        self.assertEqual(rs2['exitCode'], cg.EXIT_PASS, rs2['firstLine'])
        self.assertTrue(rs2['firstLine'].startswith('COVERAGE: complete'))
        self.assertIn('fall 8-11 stock', rs2['firstLine'])

    def test_complete_line_and_pass(self):
        fx = Fx('complete', base={'pages': ['C'], 'frames': N(0, 15, 0) + A(0, 3, 0)}, overlays={o: FULL for o in OVERLAYS})
        r = fx.run(fx.manifest())
        self.assertEqual((r['exitCode'], r['firstLine']), (cg.EXIT_PASS, 'COVERAGE: complete'))

    def test_interim_acceptance_passes_but_still_lists(self):
        fx = Fx('interim')
        r = fx.run(fx.manifest(interim=[cover('IA-1', [('climb', 4, 7), ('fall', 8, 11)])]))
        self.assertEqual(r['exitCode'], cg.EXIT_PASS, r['firstLine'])
        self.assertTrue(r['firstLine'].startswith('COVERAGE INTERIM'))
        self.assertIn('IA-1 2026-10-13', r['firstLine'])
        self.assertIn('climb 4-7 legacy', r['firstLine'])
        self.assertIn('fall 8-11 legacy', r['firstLine'])
        self.assertEqual(r['totals']['all']['interimAccepted']['legacy'], 24)
        self.assertEqual(r['totals']['all']['unwaived']['legacy'], 24)   # interim is not a waiver
        r2 = fx.run(fx.manifest('one.json', interim=[cover('IA-2', [('climb', 4, 7)])]))
        self.assertEqual(r2['exitCode'], cg.EXIT_RED)
        r3 = fx.run(fx.manifest('both.json', waivers=[cover('W', [('fall', 8, 11)])],
                                interim=[cover('IA-3', [('climb', 4, 7), ('fall', 8, 11)])]))
        self.assertEqual(r3['exitCode'], cg.EXIT_PASS)
        self.assertEqual((r3['waiversApplied']['W'], r3['interimAcceptancesApplied']['IA-3']), (12, 12))

    def test_unknown_page_hash_fails_and_is_never_covered(self):
        fx = Fx('unknown', overlays={'paint_a': {'pages': ['U'], 'frames': N(0, 3, 0) + A(0, 3, 0)}})
        r = fx.run(fx.manifest(interim=[cover('IA', [('walk', 0, 3), ('climb', 4, 7), ('fall', 8, 11)])]))
        self.assertEqual(r['exitCode'], cg.EXIT_RED)
        self.assertEqual(rng(r, 'paint_a', 'walk')['slots']['failing']['unknown'], 4)
        self.assertIn('walk 0-3 unregistered page bytes', r['firstLine'])
        refused = fx.run(fx.manifest('bad.json', interim=[cover('IA', [('walk', 0, 3)], classes=['unknown'])]))
        self.assertEqual(refused['exitCode'], cg.EXIT_REFUSED)
        fm = Fx('unknown_mask', overlays={'paint_a': {'pages': ['M'], 'frames': N(0, 3, 0) + A(0, 3, 0)}})
        rm = fm.run(fm.manifest())
        self.assertEqual(rng(rm, 'paint_a', 'walk')['normal']['unknown'], 4)
        page = next(p for p in rm['pageHashes'] if p['bank'] == 'paint_a')
        self.assertEqual(page['class'], 'unknown')

    def test_missing_or_extra_overlay_bank_refuses(self):
        fx = Fx('bank_set_missing', overlay_names=['paint_a'])   # the game has one bank ...
        fx.overlay_names = OVERLAYS                                # ... the manifest expects two
        r = fx.run(fx.manifest())
        self.assertEqual(r['exitCode'], cg.EXIT_REFUSED)
        self.assertIn("missing ['triangular/paint_a']", r['firstLine'])
        fx2 = Fx('bank_set_extra')
        fx2.bank('shields/stray_paint/body_skirmisher', OV)
        r2 = fx2.run(fx2.manifest())
        self.assertEqual(r2['exitCode'], cg.EXIT_REFUSED)
        self.assertIn("unexpected ['stray_paint']", r2['firstLine'])
        data = json.loads(fx2.manifest('count.json').read_bytes())
        data['banks']['expectedOverlayCount'] = 3
        (fx2.dir / 'count.json').write_bytes(json.dumps(data).encode('utf-8'))
        self.assertEqual(fx2.run(fx2.dir / 'count.json')['exitCode'], cg.EXIT_REFUSED)

    @staticmethod
    def _with_ranges(fx, name, rows):
        path = fx.manifest(name)
        data = json.loads(path.read_bytes())
        data['ranges'] = rows
        path.write_bytes(json.dumps(data).encode('utf-8'))
        return path

    def test_unreachable_range_needs_evidence(self):
        fx = Fx('reach')
        no_ev = range_rows()
        no_ev[3]['reachEvidence'] = None
        r = fx.run(self._with_ranges(fx, 'noev.json', no_ev))
        self.assertEqual(r['exitCode'], cg.EXIT_REFUSED)
        self.assertIn('needs reachEvidence', r['firstLine'])
        native = range_rows()
        native[3]['reach'] = 'native'
        r2 = fx.run(self._with_ranges(fx, 'native.json', native))
        self.assertEqual(r2['exitCode'], cg.EXIT_REFUSED)
        self.assertIn('must be required', r2['firstLine'])
        req = range_rows()
        req[3]['required'] = True
        req[3]['reach'] = 'unknown'
        r3 = fx.run(self._with_ranges(fx, 'unknownreach.json', req))
        self.assertEqual(r3['totals']['all']['legacy'], 36)          # 12 more relaxed slots now count
        gap = range_rows()
        gap[1]['lo'] = 5
        self.assertEqual(fx.run(self._with_ranges(fx, 'gap.json', gap))['exitCode'], cg.EXIT_REFUSED)

    def test_FP4_unreachable_evidence_must_resolve(self):
        """FP-4: required=false with a citation of a file that does not exist, or past its end, refuses."""
        fx = Fx('fp4_reach_citation')
        for name, ev, why in (('nofile.json', 'no/such/LoaderProof.cs:1', 'file not found'),
                              ('eof.json', './cite/loader.cs:999', 'past end of file'),
                              ('rangeeof.json', './cite/loader.cs:29-31', 'past end of file')):
            rows = range_rows()
            rows[1].update(reach='native-unassigned', required=False, reachEvidence=[ev])   # climb declared unreachable
            r = fx.run(self._with_ranges(fx, name, rows))
            self.assertEqual(r['exitCode'], cg.EXIT_REFUSED, (name, r['firstLine']))
            self.assertIn('load-bearing citation', r['firstLine'])
            self.assertIn(why, r['firstLine'])
        rows = range_rows()
        rows[1].update(reach='native-unassigned', required=False, reachEvidence=['./cite/loader.cs:5'])
        self.assertEqual(fx.run(self._with_ranges(fx, 'real.json', rows))['exitCode'], cg.EXIT_RED)   # fall still RED
        # drawn=false and baseDrawn=false evidence is load-bearing too
        m = fx.manifest('basedrawn.json')
        edit_json(m, lambda d: d['banks'].__setitem__('baseDrawn', {'value': False, 'evidence': 'no/such/Proof.cs:2'}))
        self.assertIn('load-bearing citation', fx.run(m)['firstLine'])
        # a supporting citation that is missing is listed, not fatal
        m2 = fx.manifest('supporting.json')
        edit_json(m2, lambda d: d['ranges'][0].__setitem__('supportingEvidence', ['no/such/log.txt:3']))
        r2 = fx.run(m2)
        self.assertEqual(r2['exitCode'], cg.EXIT_RED)
        self.assertEqual([u['ref'] for u in r2['refCheck']['unresolved']], ['no/such/log.txt:3'])

    def test_EV1_absolute_citations_refused(self):
        fx = Fx('ev1_absolute')
        rows = range_rows()
        rows[0]['reachEvidence'] = ['C:/somewhere/Loader.cs:3']
        r = fx.run(self._with_ranges(fx, 'abs.json', rows))
        self.assertEqual(r['exitCode'], cg.EXIT_REFUSED)
        self.assertIn('absolute', r['firstLine'])

    def test_FP4_waiver_quote_must_be_at_its_cited_lines(self):
        fx = Fx('fp4_quote')
        ok = fx.run(fx.manifest('ok.json', waivers=[cover('W', [('fall', 8, 11)])]))
        self.assertEqual(ok['exitCode'], cg.EXIT_RED)          # climb still legacy; the waiver itself holds
        wrong_line = fx.run(fx.manifest('line.json', waivers=[cover('W', [('fall', 8, 11)], ref='./cite/chat.txt:2')]))
        self.assertEqual(wrong_line['exitCode'], cg.EXIT_REFUSED)
        self.assertIn('the quote is not at ./cite/chat.txt:2', wrong_line['firstLine'])
        invented = fx.run(fx.manifest('inv.json', interim=[cover('IA', [('climb', 4, 7)], quote='ship it anyway')]))
        self.assertIn('the quote is not at', invented['firstLine'])
        home = fx.run(fx.manifest('home.json', waivers=[cover('W', [('fall', 8, 11)], ref='~/.claude/projects/x/s.jsonl:3')]))
        self.assertEqual(home['exitCode'], cg.EXIT_REFUSED)
        self.assertIn('local context', home['firstLine'])
        # quotation marks are folded: a record that wrote "x" as 'x' still matches
        (fx.dir / 'cite' / 'design.md').write_bytes(b"line\nand the required 'fall from ladder' we don't need that.\n")
        folded = fx.run(fx.manifest('fold.json', waivers=[cover('W', [('fall', 8, 11)], ref='./cite/design.md:2',
                                                                quote='the required "fall from ladder" we don\'t need that.')]))
        self.assertEqual(folded['exitCode'], cg.EXIT_RED, folded['firstLine'])

    def test_FP4_committed_git_citation_resolves(self):
        """The real waiver cites DESIGN.md at commit 02d85c89; a committed version is durable evidence."""
        probe = subprocess.run(['git', '-C', str(REPO), 'cat-file', '-e', '02d85c89:DESIGN.md'], capture_output=True)
        if probe.returncode != 0:
            self.skipTest('commit 02d85c89 not available')
        fx = Fx('fp4_git_ref')
        quote = ('Correct the documentation on death from disease being the third death animation needed for every '
                 'unit, and the required "fall from ladder" we don\'t need that.')
        r = fx.run(fx.manifest(waivers=[cover('W', [('fall', 8, 11)], ref='git:02d85c89:DESIGN.md:795-796', quote=quote)]))
        self.assertEqual(r['exitCode'], cg.EXIT_RED, r['firstLine'])
        self.assertEqual(r['waiversApplied'], {'W': 12})
        bad = fx.run(fx.manifest('bad.json', waivers=[cover('W', [('fall', 8, 11)], ref='git:02d85c89:DESIGN.md:700', quote=quote)]))
        self.assertIn('the quote is not at', bad['firstLine'])

    def test_bundle_overlay_replaces_and_adds_files(self):
        fx = Fx('bundle')
        bdir, src = fx.bundle('next', {'body_skirmisher': {'pages': ['C', 'C'], 'frames': N(0, 15, 0) + A(0, 3, 1)},
                                       **{f'shields/{o}/body_skirmisher': FULL for o in OVERLAYS}})
        m = fx.manifest(extra_sources=[src])
        installed = fx.run(m)
        self.assertEqual(installed['exitCode'], cg.EXIT_RED)
        cand = fx.run(m, bundle=bdir)
        self.assertEqual(cand['exitCode'], cg.EXIT_PASS, cand['firstLine'])
        self.assertEqual(cand['mode'], 'candidate')
        applied = cand['inputs']['overlay']
        self.assertTrue(any(a['target'].endswith('paint_a/body_skirmisher/page1.png') and not a['replaces'] for a in applied))
        self.assertTrue(any(a['target'].endswith('paint_a/body_skirmisher/frames.tsv') and a['replaces'] for a in applied))
        self.assertEqual(rng(cand, 'paint_a', 'climb')['resolvedSources'], {'next-export': 4})
        self.assertEqual(bank(cand, 'paint_a')['origin'], ['bundle'])
        api = fx.run(m, overrides=cg.bundle_overrides(fx.game, bdir))
        self.assertEqual(api['resolutionSha256'], cand['resolutionSha256'])
        self.assertEqual(fx.run(fx.manifest('unregistered.json'), bundle=bdir)['exitCode'], cg.EXIT_RED)

    def test_bundle_adds_a_new_bank_folder(self):
        fx = Fx('bundle_new_folder', overlay_names=['paint_a'])
        bdir, src = fx.bundle('add', {'shields/triangular/paint_a/body_skirmisher': OV})
        fx.overlay_names = OVERLAYS
        r = fx.run(fx.manifest(extra_sources=[src]), bundle=bdir)
        self.assertNotEqual(r['exitCode'], cg.EXIT_REFUSED, r['firstLine'])
        self.assertEqual(rng(r, 'triangular/paint_a', 'walk')['slots']['current'], 4)

    def test_bundle_cannot_delete_so_a_shrunk_bank_is_refused(self):
        fx = Fx('bundle_shrink')
        bdir, src = fx.bundle('shrink', {'body_skirmisher': {'pages': ['C'], 'frames': N(0, 15, 0) + A(0, 3, 0)}})
        r = fx.run(fx.manifest(extra_sources=[src]), bundle=bdir)
        self.assertEqual(r['exitCode'], cg.EXIT_REFUSED)
        self.assertIn('page1.png exists', r['firstLine'])

    def test_bundle_hash_mismatch_refuses(self):
        fx = Fx('bundle_bad_hash')
        bdir, src = fx.bundle('bad', {'shields/paint_a/body_skirmisher': FULL})
        rows = json.loads((bdir / 'new-files.json').read_bytes())
        rows[0]['sha256'] = '0' * 64
        (bdir / 'new-files.json').write_bytes(json.dumps(rows).encode('utf-8'))
        r = fx.run(fx.manifest(extra_sources=[src]), bundle=bdir)
        self.assertEqual(r['exitCode'], cg.EXIT_REFUSED)

    def test_case_insensitive_bundle_targets_replace_existing_files(self):
        fx = Fx('bundle_case')
        upper = lambda t: t.replace('BepInEx/plugins/ByzantineUnits/units/Vanguard', 'BEPINEX/Plugins/byzantineunits/UNITS/vanguard').replace('paint_a', 'PAINT_A')
        bdir, src = fx.bundle('cased', {'body_skirmisher': {'pages': ['C', 'C'], 'frames': N(0, 15, 0) + A(0, 3, 1)},
                                        **{f'shields/{o}/body_skirmisher': FULL for o in OVERLAYS}}, case=upper)
        r = fx.run(fx.manifest(extra_sources=[src]), bundle=bdir)
        self.assertEqual(r['exitCode'], cg.EXIT_PASS, r['firstLine'])
        view = cg.View(fx.game, ROOT, cg.bundle_overrides(fx.game, bdir))
        self.assertEqual(sum(1 for k in view.files if k.startswith('shields/paint_a/body_skirmisher/frames')), 1)
        self.assertEqual(view.get('shields/paint_a/body_skirmisher/frames.tsv')['rel'], 'shields/paint_a/body_skirmisher/frames.tsv')

    def test_FP5_win32_alias_targets_are_refused(self):
        fx = Fx('fp5_alias')
        src = fx.game / ROOT / 'body_skirmisher' / 'page0.png'
        for alias in (ROOT.replace('Vanguard', 'Vanguard.') + '/body_skirmisher/page0.png',
                      ROOT.replace('Vanguard', 'Vanguard ') + '/body_skirmisher/page0.png',
                      ROOT + '/body_skirmisher/page0.png.',
                      ROOT.replace('Vanguard', 'Vanguard::$DATA') + '/body_skirmisher/page0.png'):
            with self.assertRaises(cg.GateError, msg=alias) as cm:
                cg.View(fx.game, ROOT, [(alias, src)])
            self.assertIn('Win32 alias', str(cm.exception))
        short = _short_name(fx.game / 'BepInEx' / 'plugins' / 'ByzantineUnits')
        if short and short.lower() != 'byzantineunits':
            with self.assertRaises(cg.GateError):
                cg.View(fx.game, ROOT, [(f'BepInEx/plugins/{short}/units/Vanguard/body_skirmisher/page0.png', src)])
        # the real spelling in another case is not an alias
        v = cg.View(fx.game, ROOT, [(ROOT.lower() + '/body_skirmisher/page0.png', src)])
        self.assertEqual(len(v.applied), 1)

    def test_loader_rejections_refuse(self):
        fx = Fx('loader_missing_page', overlays={'paint_a': {'pages': ['C'], 'frames': N(0, 3, 0) + [(4, 0, 1)]}})
        r = fx.run(fx.manifest())
        self.assertEqual(r['exitCode'], cg.EXIT_REFUSED)
        self.assertIn('page 1 does not exist', r['firstLine'])
        fx2 = Fx('loader_dup_key', overlays={'paint_a': {'pages': ['C'], 'frames': N(0, 3, 0) + [(2, 0, 0)]}})
        r2 = fx2.run(fx2.manifest())
        self.assertEqual(r2['exitCode'], cg.EXIT_REFUSED)
        self.assertIn('duplicate key', r2['firstLine'])
        fx3 = Fx('loader_hash')
        (fx3.game / ROOT / 'shields/paint_a/body_skirmisher/page0.png').write_bytes(png(16, 16, 999))
        r3 = fx3.run(fx3.manifest())
        self.assertEqual(r3['exitCode'], cg.EXIT_REFUSED)
        self.assertIn('does not match its manifest hash', r3['firstLine'])
        fx4 = Fx('loader_extra_page')
        (fx4.game / ROOT / 'shields/paint_a/body_skirmisher/page1.png').write_bytes(png(16, 16, 998))
        self.assertIn('page1.png exists', fx4.run(fx4.manifest())['firstLine'])
        fx5 = Fx('manifest_dup_json')
        m = fx5.manifest()
        m.write_bytes(m.read_bytes().replace(b'"maxSlot": 15,', b'"maxSlot": 15, "maxSlot": 15,'))
        r5 = fx5.run(m)
        self.assertEqual(r5['exitCode'], cg.EXIT_REFUSED)
        self.assertIn("duplicate JSON key 'maxSlot'", r5['firstLine'])
        fx6 = Fx('receipt_changed')
        m6 = fx6.manifest()
        (fx6.dir / 'receipt.json').write_bytes(b'{"installedFiles": []}')
        self.assertIn('is not the receipt the manifest names', fx6.run(m6)['firstLine'])

    def test_FP1_bank_manifest_json_read_like_the_loader(self):
        """FP-1 (a): NaN/Infinity literals and nesting deeper than 64 make the loader reject the bank."""
        complete = {'pages': ['C'], 'frames': N(0, 15, 0) + A(0, 3, 0)}
        cases = (('nan', lambda d: d.__setitem__('pageTeamMaskStrengths', [float('nan'), 0.94]), 'invalid value'),
                 ('inf', lambda d: d.__setitem__('spriteScale', float('inf')), 'invalid value'),
                 ('neginf', lambda d: d.__setitem__('spriteScale', float('-inf')), 'invalid value'),
                 ('deep', lambda d: d.__setitem__('deep', functools.reduce(lambda a, _: [a], range(70), 0)), 'nesting too deep'))
        for name, fn, why in cases:
            fx = Fx('fp1_json_' + name, base=complete, overlays={o: FULL for o in OVERLAYS})
            m = fx.manifest()
            self.assertEqual(fx.run(m)['exitCode'], cg.EXIT_PASS)
            edit_json(fx.game / ROOT / 'body_skirmisher' / 'manifest.json', fn)        # json.dumps writes NaN/Infinity
            r = fx.run(m)
            self.assertEqual(r['exitCode'], cg.EXIT_REFUSED, (name, r['firstLine']))
            self.assertIn(why, r['firstLine'])
        # what the loader accepts still loads: a finite extra number field
        fx = Fx('fp1_json_finite', base=complete, overlays={o: FULL for o in OVERLAYS})
        m = fx.manifest()
        edit_json(fx.game / ROOT / 'body_skirmisher' / 'manifest.json', lambda d: d.__setitem__('pageTeamMaskStrengths', [0.0, 0.94]))
        self.assertEqual(fx.run(m)['exitCode'], cg.EXIT_PASS)

    def test_FP1_frames_numbers_read_like_the_loader(self):
        """FP-1 (b): .NET int/float parsing is ASCII-only, Int32 and single precision; ppu that rounds to 0 fails."""
        complete = {'pages': ['C'], 'frames': N(0, 15, 0) + A(0, 3, 0)}
        refused = (('ppu_overflow', 9, '1e39'), ('ppu_underflow', 9, '1e-50'), ('ppu_nbsp', 9, '64\u00a0'),
                   ('slot_arabic_digit', 0, '\u0665'), ('pivot_overflow', 7, '1e39'), ('x_int32', 3, '2147483648'),
                   ('ppu_nan_word', 9, 'NaN'), ('slot_fullwidth', 0, '\uff15'),
                   ('pivot_framework_overflow', 8, '3.4028235e38'), ('ppu_tiny', 9, '1e-31'))
        for name, col, value in refused:
            fx = Fx('fp1_frames_' + name, base=complete, overlays={o: FULL for o in OVERLAYS})
            m = fx.manifest()
            edit_frames(fx, 'body_skirmisher', 1, col, value)
            r = fx.run(m)
            self.assertEqual(r['exitCode'], cg.EXIT_REFUSED, (name, r['firstLine']))
            self.assertIn('frames.tsv line 2', r['firstLine'])
        for name, col, value in (('ppu_ascii_space', 9, '64 '), ('ppu_plus', 9, '+64'), ('pivot_dot', 7, '.5')):
            fx = Fx('fp1_frames_ok_' + name, base=complete, overlays={o: FULL for o in OVERLAYS})
            m = fx.manifest()
            edit_frames(fx, 'body_skirmisher', 1, col, value)       # .NET accepts these; so does the gate
            self.assertEqual(fx.run(m)['exitCode'], cg.EXIT_PASS, name)

    def test_FP2_registered_bytes_are_current_only_for_supplied_ranges(self):
        """FP-2: a re-saved legacy page registered through an export receipt is not current art."""
        fx = Fx('fp2_resave')
        base = fx.game / ROOT / 'body_skirmisher'
        old_c, old_m = (base / 'page0.png').read_bytes(), (base / 'page0_m.png').read_bytes()
        new_c, new_m = resave(old_c), resave(old_m)
        self.assertNotEqual(sha(new_c), sha(old_c))
        bdir = fx.dir / 'repack'
        (bdir / 'src').mkdir(parents=True)
        (bdir / 'src' / 'page0.png').write_bytes(new_c)
        (bdir / 'src' / 'page0_m.png').write_bytes(new_m)
        md = json.loads((base / 'manifest.json').read_bytes())
        md['pages'][0]['sha256'], md['pages'][0]['maskSha256'] = sha(new_c), sha(new_m)
        mj = json.dumps(md, indent=1).encode('utf-8')
        (bdir / 'src' / 'manifest.json').write_bytes(mj)
        rows = [{'target': f'{ROOT}/body_skirmisher/{f}', 'source': f'src/{f}', 'sha256': sha(d),
                 'replaces': sha((base / f).read_bytes())} for f, d in (('page0.png', new_c), ('page0_m.png', new_m), ('manifest.json', mj))]
        (bdir / 'new-files.json').write_bytes(json.dumps(rows, indent=1).encode('utf-8'))
        pages = [{'sha256': sha(new_c), 'maskSha256': sha(new_m), 'ref': './cite/export_receipt.json:1'}]
        # an honest registration: the repack supplies walk only, so climb and fall on it are uncertified
        # (shown without fingerprints; with them the page is look 2 by its pixels, below)
        honest = fx.run(fx.manifest('honest.json', extra_sources=[current_source('repack', pages=pages, supplies=['walk'])],
                                    fingerprints=False), bundle=bdir)
        self.assertEqual(honest['exitCode'], cg.EXIT_RED, honest['firstLine'])
        self.assertIn('climb 4-7 page bytes not registered for this range', honest['firstLine'])
        self.assertEqual(rng(honest, 'base', 'climb')['unknownRequests'], {'rangeNotSupplied': 8})
        honest_fp = fx.run(fx.manifest('honest_fp.json', extra_sources=[current_source('repack', pages=pages, supplies=['walk'])]),
                           bundle=bdir)
        self.assertIn('climb 4-7 legacy', honest_fp['firstLine'])
        # a registration that claims climb and fall: the pixel fingerprint still finds look-2 pixels
        claimed = fx.run(fx.manifest('claimed.json', extra_sources=[current_source('repack', pages=pages)]), bundle=bdir)
        self.assertEqual(claimed['exitCode'], cg.EXIT_RED, claimed['firstLine'])
        self.assertIn('climb 4-7 legacy', claimed['firstLine'])
        p0 = next(p for p in claimed['pageHashes'] if p['bank'] == 'base' and p['page'] == 0)
        self.assertEqual((p0['class'], p0['via']), ('legacy', 'pixelFingerprint'))
        # without fingerprints the same dishonest claim would pass: supplies are a reviewed claim (README)
        nofp = fx.run(fx.manifest('nofp.json', extra_sources=[current_source('repack', pages=pages)], fingerprints=False), bundle=bdir)
        self.assertEqual(nofp['exitCode'], cg.EXIT_PASS)

    def test_FP2_supplies_must_agree_with_the_ranges(self):
        fx = Fx('fp2_supplies_rules')
        rows = range_rows()
        rows[1]['appearanceVersion'] = 'look-2'               # climb is still the old appearance ...
        r = fx.run(GateTests._with_ranges(fx, 'appearance.json', rows))   # ... but the fixture source supplies it
        self.assertEqual(r['exitCode'], cg.EXIT_REFUSED)
        self.assertIn("climb.appearanceVersion is 'look-2'", r['firstLine'])
        rows = range_rows()
        rows[2]['approval'] = None
        r2 = fx.run(GateTests._with_ranges(fx, 'approval.json', rows))
        self.assertIn('fall has no approval', r2['firstLine'])
        m = fx.manifest('nosupplies.json')
        edit_json(m, lambda d: d['provenance']['sources'][0].pop('supplies'))
        self.assertIn('missing "supplies"', fx.run(m)['firstLine'])
        m2 = fx.manifest('wildcard.json')
        edit_json(m2, lambda d: d['provenance']['sources'][0]['supplies'].__setitem__('ranges', ['*']))
        self.assertIn("no manifest range named '*'", fx.run(m2)['firstLine'])

    def test_FP2_fingerprint_must_match_its_page(self):
        fx = Fx('fp2_fingerprint_mismatch')
        m = fx.manifest()
        edit_json(m, lambda d: d['provenance']['sources'][1]['pages'][0]['pixelFingerprint'].__setitem__('sha256', '1' * 64))
        r = fx.run(m)
        self.assertEqual(r['exitCode'], cg.EXIT_REFUSED)
        self.assertIn('pixelFingerprint', r['firstLine'])

    def test_extra_bank_absent_is_stock(self):
        fx = Fx('extra_bank', base={'pages': ['C'], 'frames': N(0, 15, 0) + A(0, 3, 0)}, overlays={o: FULL for o in OVERLAYS})
        projectile = {'name': 'projectile', 'path': 'body_javelin', 'file': 'body_javelin', 'maxSlot': 3, 'absent': 'stock',
                      'drawn': {'value': True, 'evidence': None},
                      'ranges': [{'name': 'javelin_turntable', 'lo': 0, 'hi': 3, 'reach': 'native', 'required': True,
                                  'action': 'projectile', 'approval': None, 'appearanceVersion': None,
                                  'exportReceipt': None, 'reachEvidence': None}]}
        r = fx.run(fx.manifest(extraBanks=[projectile]))
        self.assertEqual(r['exitCode'], cg.EXIT_RED)
        self.assertEqual(r['totals']['extra']['stock'], 4)
        self.assertIn('javelin_turntable 0-3 stock', r['firstLine'])
        w = cover('W-P', [('javelin_turntable', 0, 3)], classes=['stock'], banks=['projectile'])
        self.assertEqual(fx.run(fx.manifest('w.json', extraBanks=[projectile], waivers=[w]))['exitCode'], cg.EXIT_PASS)

    def test_report_cli_and_render(self):
        fx = Fx('cli')
        m = fx.manifest(waivers=[cover('W1', [('fall', 8, 11)])])
        out, md = fx.dir / 'out' / 'report.json', fx.dir / 'out' / 'COVERAGE.md'
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cg.main(['--manifest', str(m), '--game', str(fx.game), '--out', str(out), '--render', str(md)])
        self.assertEqual(code, cg.EXIT_RED)
        first = buf.getvalue().splitlines()[0]
        report = json.loads(out.read_bytes())
        self.assertEqual(first, report['firstLine'])
        self.assertEqual(report['manifest']['sha256'], sha(m.read_bytes()))
        self.assertEqual(len(report['pageHashes']), 2 + len(OVERLAYS))
        self.assertTrue(all(len(p['sha256']) == 64 and len(p['maskSha256']) == 64 for p in report['pageHashes']))
        for k in ('legacy', 'stock', 'unknown', 'waived', 'interimAccepted', 'current'):
            self.assertIn(k, report['totals']['all'])
        self.assertEqual(set(rng(report, 'paint_a', 'walk')), {'name', 'lo', 'hi', 'reach', 'required', 'normal', 'alternate',
                                                              'slots', 'filledFromBase', 'resolvedSources', 'unknownRequests'})
        text = md.read_text(encoding='utf-8')
        self.assertIn(report['firstLine'], text)
        self.assertNotIn('\u2014', text)
        self.assertIn('| W1 |', text)
        # EV-1: the rendered document holds no machine path and no timestamp, so re-rendering is stable
        self.assertNotIn(str(fx.game), text)
        self.assertNotIn(report['generatedAt'], text)
        with contextlib.redirect_stdout(io.StringIO()):
            cg.main(['--manifest', str(m), '--game', str(fx.game), '--out', str(out), '--render', str(md)])
        self.assertEqual(md.read_text(encoding='utf-8'), text)
        bad = fx.dir / 'broken.json'
        bad.write_bytes(b'{"schema": "nope"}')
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(cg.main(['--manifest', str(bad), '--game', str(fx.game), '--out', str(fx.dir / 'out' / 'r3.json')]), cg.EXIT_REFUSED)
        self.assertTrue(buf.getvalue().startswith('COVERAGE REFUSED'))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(cg.main(['--manifest', str(m), '--game', str(fx.game), '--out', str(fx.game / 'r.json')]), cg.EXIT_REFUSED)
        self.assertFalse((fx.game / 'r.json').exists())


def _short_name(path):
    """The 8.3 short name of path's last component, or None when the volume does not generate them."""
    try:
        buf = ctypes.create_unicode_buffer(1024)
        if ctypes.windll.kernel32.GetShortPathNameW(str(path), buf, 1024):
            return Path(buf.value).name
    except (AttributeError, OSError):
        return None
    return None


def write_registry(fx, manifest, root=ROOT):
    reg = fx.dir / 'registry.json'
    reg.write_bytes(json.dumps({'schema': cg.REGISTRY_SCHEMA, 'manifests': [
        {'unit': 'fixture:vanguard', 'manifest': str(manifest), 'installRoot': root}]}).encode('utf-8'))
    return reg


class InstallerHookTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        import install_abi_migration as inst
        cls.inst = inst
        # The hook is parked as tools/art_coverage/installer_hook.patch until the troop-dds transaction can take
        # it (README "Installer hook: parked"); until then the tests that drive the installer are skipped, while
        # installer_check(), which the hook calls, is still tested directly.
        cls.hooked = hasattr(inst, '_gate')
        if cls.hooked:
            assert inst._gate() is cg, 'installer and tests must share one coverage_gate module'

    def setUp(self):
        body = inspect.getsource(getattr(self, self._testMethodName))
        if not self.hooked and ('self.inst' in body or 'self._dry_run' in body):
            self.skipTest('installer hook parked: tools/abi/install_abi_migration.py does not call the gate yet')

    @contextlib.contextmanager
    def registry(self, fx, manifest, root=ROOT):
        saved = cg.installer_check
        cg.installer_check = functools.partial(saved, registry=write_registry(fx, manifest, root), require_committed=False)
        try:
            yield
        finally:
            cg.installer_check = saved

    @contextlib.contextmanager
    def git(self, fn):
        saved = cg._git_dirty
        cg._git_dirty = fn
        try:
            yield
        finally:
            cg._git_dirty = saved

    def test_touched_is_case_insensitive_and_segment_bounded(self):
        e = [{'manifest': 'm', 'installRoot': ROOT}]
        self.assertEqual(len(cg.touched(e, ['bepinex/PLUGINS/byzantineunits/units/VANGUARD/shields/x/body_skirmisher/page0.png'])), 1)
        self.assertEqual(len(cg.touched(e, ['BepInEx\\plugins\\ByzantineUnits\\units\\Vanguard\\button.png'])), 1)
        self.assertEqual(cg.touched(e, ['BepInEx/plugins/ByzantineUnits/units/VanguardExtra/page0.png']), [])
        self.assertEqual(cg.touched(e, ['BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll']), [])
        self.assertEqual(cg.touched(e, ['BepInEx/plugins/ByzantineUnits/units/Hoplite/body/page0.png']), [])

    def test_repo_registry_names_the_vanguard_root(self):
        entries = cg.load_registry(REPO)
        self.assertIn(cg.key(ROOT), [cg.key(e['installRoot']) for e in entries])

    def test_hook_triggers_only_for_the_root(self):
        fx = Fx('hook_scope')
        m = fx.manifest()
        plan_out = [{'target': 'BepInEx/plugins/Other/Other.dll'}]
        plan_in = [{'target': ROOT.lower() + '/shields/paint_a/body_skirmisher/frames.tsv'}]
        with self.registry(fx, m):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(self.inst.art_coverage(fx.game, plan_out, (), 'candidate'), [])
            self.assertEqual(buf.getvalue(), '')
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), self.assertRaises(SystemExit) as cm:
                self.inst.art_coverage(fx.game, plan_in, (), 'candidate')
            self.assertTrue(str(cm.exception.code).startswith('COVERAGE RED'), cm.exception.code)
            self.assertTrue(buf.getvalue().startswith('COVERAGE RED'))
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(RuntimeError):
                self.inst.art_coverage(fx.game, plan_in, (), 'installed', RuntimeError)
        ok = fx.manifest('interim.json', interim=[cover('IA', [('climb', 4, 7), ('fall', 8, 11)])])
        with self.registry(fx, ok):
            with contextlib.redirect_stdout(io.StringIO()):
                res = self.inst.art_coverage(fx.game, plan_in, (), 'candidate')
            self.assertEqual(res[0]['exit'], cg.EXIT_PASS)
            self.assertTrue(res[0]['firstLine'].startswith('COVERAGE INTERIM'))

    def test_missing_dirty_or_foreign_manifest_refuses(self):
        fx = Fx('hook_manifest_checks')
        targets = [ROOT + '/button.png']
        reg = write_registry(fx, fx.dir / 'absent.json')
        r = cg.installer_check(REPO, fx.game, targets, (), 'candidate', registry=reg, require_committed=False)
        self.assertEqual(r[0]['exit'], cg.EXIT_REFUSED)
        self.assertIn('is missing', r[0]['firstLine'])
        m = fx.manifest()
        reg = write_registry(fx, m, 'BepInEx/plugins/ByzantineUnits/units')
        r = cg.installer_check(REPO, fx.game, targets, (), 'candidate', registry=reg, require_committed=False)
        self.assertIn('the registry says', r[0]['firstLine'])
        reg = write_registry(fx, m)
        # fx.dir stands in for the repository root: the manifest is inside it; git is stubbed per path
        with self.git(lambda repo, paths, ignored=False: ' M ' + paths[0] if paths[0].endswith('coverage.json') else ''):
            r = cg.installer_check(fx.dir, fx.game, targets, (), 'candidate', registry=reg, require_committed=True)
            self.assertEqual(r[0]['exit'], cg.EXIT_REFUSED)
            self.assertIn('manifest has uncommitted changes', r[0]['firstLine'])
        with self.git(lambda repo, paths, ignored=False: ''):
            r = cg.installer_check(fx.dir, fx.game, targets, (), 'candidate', registry=reg, require_committed=True)
            self.assertEqual(r[0]['exit'], cg.EXIT_RED)
            r = cg.installer_check(fx.dir / 'elsewhere', fx.game, targets, (), 'candidate', registry=reg, require_committed=True)
            self.assertIn('outside the repository', r[0]['firstLine'])

    def test_FP3_RU2_uncommitted_gate_or_registry_refuses_every_install(self):
        """FP-3/RU-2: an uncommitted registry or gate code must not silently switch the gate off."""
        fx = Fx('fp3_registry')
        typo = fx.dir / 'registry_typo.json'
        typo.write_bytes(json.dumps({'schema': cg.REGISTRY_SCHEMA, 'manifests': [
            {'manifest': 'art/vanguard/COVERAGE.json', 'installRoot': 'BepInEx/plugins/ByzantineUnits/unit/Vanguard'}]}).encode())
        empty = fx.dir / 'registry_empty.json'
        empty.write_bytes(json.dumps({'schema': cg.REGISTRY_SCHEMA, 'manifests': []}).encode())
        dirty = lambda repo, paths, ignored=False: ' M tools/art_coverage/registry.json' if paths == [cg.GATE_DIR] else ''
        with self.git(dirty):
            for reg in (typo, empty):
                for target in (ROOT + '/body_skirmisher/page0.png', 'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'):
                    with self.assertRaises(cg.GateError) as cm:
                        cg.installer_check(REPO, fx.game, [target], (), 'candidate', registry=reg, require_committed=True)
                    self.assertIn('uncommitted', str(cm.exception))
            with self.assertRaises(SystemExit) as cm, contextlib.redirect_stdout(io.StringIO()):
                saved = cg.installer_check
                cg.installer_check = functools.partial(saved, registry=empty)
                try:
                    self.inst.art_coverage(fx.game, [{'target': 'BepInEx/plugins/Other/Other.dll'}], (), 'candidate')
                finally:
                    cg.installer_check = saved
            self.assertTrue(str(cm.exception.code).startswith('COVERAGE REFUSED: tools/art_coverage'), cm.exception.code)
        # committed: a typo or empty registry is the committed truth and touches nothing
        with self.git(lambda repo, paths, ignored=False: ''):
            self.assertEqual(cg.installer_check(REPO, fx.game, [ROOT + '/x.png'], (), 'candidate', registry=empty), [])

    def test_FP4_load_bearing_evidence_must_be_committed_for_an_install(self):
        fx = Fx('fp4_evidence_committed')
        m = fx.manifest()
        reg = write_registry(fx, m)
        seen = []

        def fake(repo, paths, ignored=False):
            seen.append((list(paths), ignored))
            return '!! cite/loader.cs' if ignored else ''
        with self.git(fake):
            r = cg.installer_check(fx.dir, fx.game, [ROOT + '/button.png'], (), 'candidate', registry=reg, require_committed=True)
        self.assertEqual(r[0]['exit'], cg.EXIT_REFUSED)
        self.assertIn('load-bearing citations', r[0]['firstLine'])
        checked = next(p for p, ig in seen if ig)
        self.assertIn('cite/loader.cs', checked)          # banks.evidence and the relaxed range's reach evidence
        self.assertNotIn('coverage.json', checked)        # the manifest itself has its own check

    def test_readback_must_match_the_certified_candidate(self):
        fx = Fx('readback')
        bdir, src = fx.bundle('next', {'body_skirmisher': {'pages': ['C', 'C'], 'frames': N(0, 15, 0) + A(0, 3, 1)},
                                       **{f'shields/{o}/body_skirmisher': FULL for o in OVERLAYS}})
        m = fx.manifest(extra_sources=[src])
        reg = write_registry(fx, m)
        targets = [ROOT + '/body_skirmisher/frames.tsv']
        cand = cg.installer_check(REPO, fx.game, targets, cg.bundle_overrides(fx.game, bdir), 'under-lock',
                                  registry=reg, require_committed=False, report_dir=fx.dir / 'reports')
        self.assertEqual(cand[0]['exit'], cg.EXIT_PASS, cand[0]['firstLine'])
        self.assertTrue(Path(cand[0]['reportPath']).is_file())
        back = cg.installer_check(REPO, fx.game, targets, (), 'installed', registry=reg, require_committed=False, expect=cand)
        self.assertEqual(back[0]['exit'], cg.EXIT_REFUSED)
        self.assertIn('resolve differently from the certified candidate', back[0]['firstLine'])
        again = cg.installer_check(REPO, fx.game, targets, cg.bundle_overrides(fx.game, bdir), 'under-lock',
                                   registry=reg, require_committed=False)
        self.assertEqual(again[0]['exit'], cg.EXIT_PASS)
        summary = cg.receipt_summary(cand, again)
        self.assertEqual([s['phase'] for s in summary], ['under-lock', 'under-lock'])
        self.assertNotIn('report', summary[0])
        self.assertNotIn('_ctx', summary[0])
        json.dumps(summary)                                    # the receipt summary is serialisable

    def test_RU3_readback_uses_the_manifest_certified_under_the_lock(self):
        fx = Fx('ru3_readback')
        m = fx.manifest(interim=[cover('IA', [('climb', 4, 7), ('fall', 8, 11)])])
        reg = write_registry(fx, m)
        targets = [ROOT + '/button.png']
        lock = cg.installer_check(REPO, fx.game, targets, (), 'under-lock', registry=reg, require_committed=False)
        self.assertEqual(lock[0]['exit'], cg.EXIT_PASS)
        edit_json(m, lambda d: d.__setitem__('interimAcceptances', []))     # another session edits the manifest
        reg.write_bytes(b'{ broken')                                        # ... and the registry
        back = cg.installer_check(REPO, fx.game, targets, (), 'installed', registry=reg, require_committed=True, expect=lock)
        self.assertEqual(back[0]['exit'], cg.EXIT_PASS, back[0]['firstLine'])
        self.assertTrue(back[0]['manifestChangedSinceLock'])
        self.assertEqual(back[0]['manifestSha256'], lock[0]['manifestSha256'])
        self.assertEqual(cg.installer_check(REPO, fx.game, targets, (), 'installed', expect=[]), [])

    def test_RU4_red_refusal_says_whose_red_and_how_out(self):
        fx = Fx('ru4_hint')
        m = fx.manifest()
        button = fx.dir / 'button.png'
        button.write_bytes(png(4, 4, 3))
        with self.registry(fx, m):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), self.assertRaises(SystemExit) as cm:
                self.inst.art_coverage(fx.game, [{'target': ROOT + '/button.png'}], [(ROOT + '/button.png', button)], 'candidate')
        msg = str(cm.exception.code).splitlines()
        self.assertTrue(msg[0].startswith('COVERAGE RED'))
        self.assertIn('the art already installed is RED, not this bundle', msg[1])
        self.assertIn('Registering a new export', msg[1])
        self.assertIn('interim acceptance', msg[1])
        self.assertTrue(msg[2].startswith('REFUSED: art coverage gate (candidate)'))
        bdir, src = fx.bundle('climb_only', {'shields/paint_a/body_skirmisher': FULL})
        with self.registry(fx, fx.manifest('m2.json', extra_sources=[src])):
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as cm2:
                self.inst.art_coverage(fx.game, [{'target': ROOT + '/shields/paint_a/body_skirmisher/page1.png'}],
                                       cg.bundle_overrides(fx.game, bdir), 'candidate')
        self.assertIn('The candidate (installed art plus this bundle) is RED', str(cm2.exception.code).splitlines()[1])

    def test_RU5_io_errors_are_named(self):
        fx = Fx('ru5_errors')
        m = fx.manifest(interim=[cover('IA', [('climb', 4, 7), ('fall', 8, 11)])])
        blocker = fx.dir / 'not_a_dir'
        blocker.write_bytes(b'x')
        with self.registry(fx, m), self.assertRaises(SystemExit) as cm, contextlib.redirect_stdout(io.StringIO()):
            self.inst.art_coverage(fx.game, [{'target': ROOT + '/body_skirmisher/frames.tsv'}], (), 'under-lock',
                                   report_dir=blocker / 'sub')
        self.assertIn('art coverage gate I/O error (under-lock)', str(cm.exception.code))
        self.assertNotIn('registry', str(cm.exception.code))
        bad = fx.dir / 'bad_registry.json'
        bad.write_bytes(b'{"schema": "byz-art-coverage-registry/1", "manifests": [')
        saved = cg.installer_check
        cg.installer_check = functools.partial(saved, registry=bad, require_committed=False)
        try:
            with self.assertRaises(SystemExit) as cm2, contextlib.redirect_stdout(io.StringIO()):
                self.inst.art_coverage(fx.game, [{'target': 'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'}], (), 'candidate')
        finally:
            cg.installer_check = saved
        self.assertIn('art coverage registry unreadable', str(cm2.exception.code))

    def test_FP5_alias_targets_refused_by_the_installer_hook(self):
        fx = Fx('fp5_hook')
        m = fx.manifest(interim=[cover('IA', [('climb', 4, 7), ('fall', 8, 11)])])
        aliases = [ROOT.replace('Vanguard', 'Vanguard.') + '/body_skirmisher/page0.png']
        short = _short_name(fx.game / 'BepInEx' / 'plugins' / 'ByzantineUnits')
        if short and short.lower() != 'byzantineunits':
            aliases.append(f'BepInEx/plugins/{short}/units/Vanguard/body_skirmisher/page0.png')
        with self.registry(fx, m):
            for alias in aliases:
                with self.assertRaises(SystemExit) as cm, contextlib.redirect_stdout(io.StringIO()):
                    self.inst.art_coverage(fx.game, [{'target': alias}], (), 'candidate')
                self.assertIn('Win32 alias', str(cm.exception.code))
            with contextlib.redirect_stdout(io.StringIO()):     # an alias outside every art root is not the gate's business
                self.assertEqual(self.inst.art_coverage(fx.game, [{'target': 'BepInEx/plugins/Other./x.dll'}], (), 'candidate'), [])

    def test_RU6_importing_the_installer_does_not_run_gate_code(self):
        code = ('import sys; sys.path.insert(0, %r); import install_abi_migration; '
                'print("coverage_gate" in sys.modules)') % str(REPO / 'tools' / 'abi')
        p = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, cwd=str(RUN.parent))
        self.assertEqual(p.stdout.strip(), 'False', p.stderr)

    def _dry_run(self, fx, bundle):
        inst = self.inst
        saved = {k: getattr(inst, k) for k in ('tools_commit', 'game_closed', 'no_other_installer', 'built')}
        argv = sys.argv
        inst.tools_commit, inst.game_closed, inst.no_other_installer = (lambda: 'fixture'), (lambda: None), (lambda: None)
        inst.built = lambda tool: Path('fixture-' + tool + '.dll')
        sys.argv = ['install_abi_migration.py', '--game', str(fx.game), '--bundle', str(bundle), '--dry-run',
                    '--receipt-dir', str(fx.dir / 'receipts')]
        assert 'steamapps' not in str(fx.game).lower()
        buf, code = io.StringIO(), None
        try:
            with contextlib.redirect_stdout(buf):
                inst.main()
        except SystemExit as e:
            code = e.code
        finally:
            sys.argv = argv
            for k, v in saved.items():
                setattr(inst, k, v)
        return buf.getvalue(), code

    def test_installer_dry_run_on_fixture(self):
        fx = Fx('installer_dry_run')
        red_bundle, src = fx.bundle('climb_only', {'shields/paint_a/body_skirmisher': FULL})
        m = fx.manifest(extra_sources=[src])
        with self.registry(fx, m):
            out, code = self._dry_run(fx, red_bundle)
        self.assertTrue(str(code).startswith('COVERAGE RED'), code)   # refusal message starts with the gate line
        self.assertTrue(out.startswith('COVERAGE RED'), out[:200])     # and it is the first thing printed
        self.assertNotIn('DRY RUN', out)
        fx2 = Fx('installer_dry_run_pass')
        bdir, src2 = fx2.bundle('all', {'body_skirmisher': {'pages': ['C', 'C'], 'frames': N(0, 15, 0) + A(0, 3, 1)},
                                        **{f'shields/{o}/body_skirmisher': FULL for o in OVERLAYS}})
        with self.registry(fx2, fx2.manifest(extra_sources=[src2])):
            out, code = self._dry_run(fx2, bdir)
        self.assertIsNone(code, code)
        self.assertEqual(out.splitlines()[0], 'COVERAGE: complete')
        self.assertIn('DRY RUN: every precondition passed', out)
        fx3 = Fx('installer_dry_run_other')
        other = fx3.dir / 'other_bundle'
        (other / 'src').mkdir(parents=True)
        (other / 'src' / 'note.png').write_bytes(png(4, 4, 7))
        (other / 'new-files.json').write_bytes(json.dumps([{'target': 'BepInEx/plugins/Other/note.png', 'source': 'src/note.png',
                                                            'sha256': sha(png(4, 4, 7)), 'version': '1'}]).encode('utf-8'))
        with self.registry(fx3, fx3.dir / 'never_read.json'):
            out, code = self._dry_run(fx3, other)
        self.assertIsNone(code, code)
        self.assertTrue(out.startswith('{'), out[:80])
        self.assertNotIn('COVERAGE', out)

    def test_install_calls_gate_under_lock_before_first_write_and_reads_back(self):
        src = inspect.getsource(self.inst.install)
        lock = src.index("'under-lock'")
        self.assertLess(lock, src.index("shutil.copy2(f['source'], tmp)"))
        self.assertLess(lock, src.index("shutil.copy2(i['migrated'], tmp)"))
        self.assertLess(src.index('raise SystemExit(\'REFUSED: migrated target changed before write'), lock)
        back = src.index("'installed', RuntimeError")
        self.assertLess(src.index('newly_broken = broken_set'), back)
        self.assertLess(back, src.index('except Exception as e:'))
        self.assertIn("'artCoverage': _gate().receipt_summary(coverage_lock, coverage_installed)", src)
        main = inspect.getsource(self.inst.main)
        cand = main.index("'candidate')")
        self.assertLess(cand, main.index('if a.dry_run'))
        self.assertLess(cand, main.index('install_lock.acquire'))
        self.assertLess(cand, main.index("print(json.dumps({'backup'"))


class CommittedFilesTests(unittest.TestCase):
    """EV-1/EV-2: the files meant to be committed are portable and their evidence is in the repository."""

    def test_EV1_no_personal_paths(self):
        ps1 = (REPO / 'tools' / 'check_personal_paths.ps1').read_text(encoding='utf-8')
        pattern = re.compile(re.search(r"\[string\]\$Pattern = '([^']*)'", ps1).group(1))
        files = [REAL_MANIFEST, REAL_MANIFEST.with_suffix('.md')] + \
            [p for p in HERE.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
        hits = [f'{p.relative_to(REPO)}:{i}' for p in files if p.is_file()
                for i, line in enumerate(p.read_text(encoding='utf-8', errors='replace').splitlines(), 1) if pattern.search(line)]
        self.assertEqual(hits, [])

    def test_EV2_decompile_citations_are_in_the_committed_excerpt(self):
        import make_excerpt
        excerpt = 'tools/art_coverage/evidence/ByzantineUnits-178aedb3.decompiled.excerpt.cs'
        argv = ['--check', '--manifest', str(REAL_MANIFEST), '--out', str(REPO / excerpt)]
        full = os.environ.get('BYZ_DECOMPILE_178AEDB3')
        if full:
            argv += ['--source', full]
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            self.assertEqual(make_excerpt.main(argv), 0, buf.getvalue())
        refs = [r for _w, r in cg.all_refs(json.loads(REAL_MANIFEST.read_bytes())) if 'decompiled' in r]
        self.assertTrue(refs)
        self.assertTrue(all(r.startswith(excerpt + ':') for r in refs), refs)

    def test_EV2_excerpt_and_receipt_hashes_survive_a_recheckout(self):
        """core.autocrlf decides whether a checkout has CRLF or LF bytes; the excerpt check and the receipt and
        manifest hashes must hold for both (verifier finding, 2026-10-13)."""
        import make_excerpt
        src = REPO / 'tools/art_coverage/evidence/ByzantineUnits-178aedb3.decompiled.excerpt.cs'
        lf = src.read_bytes().replace(b'\r\n', b'\n')
        for form, data in (('lf', lf), ('crlf', lf.replace(b'\n', b'\r\n'))):
            d = RUN / ('recheckout_' + form)
            d.mkdir(parents=True, exist_ok=False)
            (d / src.name).write_bytes(data)
            (d / src.with_suffix('.json').name).write_bytes(src.with_suffix('.json').read_bytes())
            argv = ['--check', '--manifest', str(REAL_MANIFEST), '--out', str(d / src.name)]
            with contextlib.redirect_stdout(io.StringIO()) as buf:
                self.assertEqual(make_excerpt.main(argv), 0, form + ': ' + buf.getvalue())
            self.assertEqual(cg.text_sha(data), cg.text_sha(lf))
        receipt = (REPO / 'art/vanguard/game_ready_r138/install_receipt.json').read_bytes().replace(b'\r\n', b'\n')
        want = [s['receiptSha256'] for s in json.loads(REAL_MANIFEST.read_bytes())['provenance']['sources'] if 'receipt' in s]
        self.assertTrue(want)
        for data in (receipt, receipt.replace(b'\n', b'\r\n')):
            self.assertIn(cg.text_sha(data), [w.upper() for w in want])


@unittest.skipUnless((GAME / ROOT).is_dir(), 'installed game not present')
class InstalledParityTest(unittest.TestCase):
    """Read-only: the gate on the installed game reproduces the V-15 audit (17,856 legacy over 18 overlays,
    1,152 of them waived ladder fall, 16,704 un-waived)."""

    def test_parity_with_v15_audit(self):
        r = cg.run(PARITY_MANIFEST, GAME, repo=REPO)
        self.assertEqual(r['exitCode'], cg.EXIT_RED, r['firstLine'])
        ov = r['totals']['overlays']
        self.assertEqual(ov['legacy'], 17856)
        self.assertEqual(ov['waived']['legacy'], 1152)
        self.assertEqual(ov['unwaived']['legacy'], 16704)
        self.assertEqual(ov['current'], 18 * 2776)
        self.assertEqual(ov['unknown'], 0)
        self.assertEqual(r['totalsByRequest']['overlays']['normal']['legacy'], 17856)
        self.assertEqual(r['totalsByRequest']['overlays']['alternate']['legacy'], 17856)
        self.assertEqual(r['unrequiredTotals']['overlays']['legacy'], 11520)      # relaxed clips 2428-3195
        overlays = [b for b in r['banks'] if b['kind'] == 'overlay']
        self.assertEqual(len(overlays), 18)
        for b in overlays:
            req = [x for x in b['ranges'] if x['required']]
            self.assertEqual(sum(x['slots']['legacy'] for x in req), 992, b['bank'])
            self.assertEqual(sum(x['slots']['current'] for x in req), 2776, b['bank'])
        base = r['totals']['base']
        self.assertEqual((base['legacy'], base['waived']['legacy'], base['current']), (992, 64, 2776))
        self.assertEqual(bank(r, 'base')['unreferencedPages'], ['page2.png', 'page3.png'])
        self.assertTrue(r['firstLine'].startswith('COVERAGE RED'))
        for action in ('climb 888-983 legacy', 'throw 1496-1751 legacy', 'death_arrow_111 1752-1943 legacy',
                       'death_backward_114_116 1944-2135 legacy', 'death_forward_113 2172-2363 legacy',
                       'ladder_fall_112 2364-2427 legacy (1216 slots, waiver W-LADDER-FALL)'):
            self.assertIn(action, r['firstLine'])

    def test_real_manifest_on_installed_bytes(self):
        r = cg.run(REAL_MANIFEST, GAME, repo=REPO)
        self.assertEqual(r['exitCode'], cg.EXIT_RED, r['firstLine'])
        ov = r['totals']['overlays']
        self.assertEqual((ov['legacy'], ov['waived']['legacy'], ov['unwaived']['legacy'], ov['unknown']), (17856, 1152, 16704, 0))
        self.assertEqual(r['refCheck']['unresolved'], [])
        self.assertEqual(r['refCheck']['beyondEndOfFile'], [])
        legacy_pages = [p for p in r['pageHashes'] if p['class'] == 'legacy']
        self.assertEqual(sorted((p['bank'], p['name']) for p in legacy_pages), [('base', 'page0.png'), ('base', 'page1.png')])

    def test_FP4_fake_unreachable_citations_refused_on_real_install(self):
        """The reviewer's experiment: declare the legacy ranges unreachable with citations of missing files."""
        m = json.loads(REAL_MANIFEST.read_bytes())
        for r in m['ranges']:
            if r['name'] in ('climb', 'throw', 'death_arrow_111', 'death_backward_114_116', 'death_forward_113'):
                r['reach'], r['required'], r['reachEvidence'] = 'native-unassigned', False, ['no/such/LoaderProof.cs:1']
        m['extraBanks'][0]['drawn'] = {'value': False, 'evidence': 'no/such/ProjectileProof.cs:2'}
        fx_dir = RUN / 'fp4_real_fake_unreachable'
        fx_dir.mkdir(parents=True, exist_ok=False)
        path = REPO / 'art' / 'vanguard' / 'COVERAGE.json'
        fake = fx_dir / 'COVERAGE.fake_unreachable.json'
        fake.write_bytes(json.dumps(m).encode('utf-8'))
        self.assertTrue(path.is_file())
        r = cg.run(fake, GAME, repo=REPO)
        self.assertEqual(r['exitCode'], cg.EXIT_REFUSED, r['firstLine'])
        self.assertIn('no/such/LoaderProof.cs:1 (file not found)', r['firstLine'])


if __name__ == '__main__':
    unittest.main()
