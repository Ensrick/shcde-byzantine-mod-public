"""Version-pinned DDS coverage context issued only by the complete real plan guards.

Transport preservation is independent of strict artwork acceptance. No JSON flag,
new registration, waiver, fixture context or supplied callback can issue a context.
"""
import copy
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import types

REL = 'runtime/troop-dds-20261012'
GATE = 'tools/art_coverage/coverage_gate.py'
REGISTRY = 'tools/art_coverage/registry.json'
MANIFEST = 'art/vanguard/COVERAGE.json'
MANIFEST_SHA = 'e3b65d722355e60b0e0a49c913930afc14f91728111b4ff046d6fb95ea793257'
UNITS = 'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'
ROOT = 'BepInEx/plugins/ByzantineUnits/units/Vanguard'
POLICY = 'original-art-transport-preservation/1'
HISTORY_COMMIT = '02d85c89bd4c442f0849fa5403cf48bbefa9853b'
HISTORY_REF = 'git:02d85c89:DESIGN.md'
HISTORY_SHA = 'f7922994ed4732ea6b5b93cfeb9c4dde44d3a9df92cc364da9cf00274304e935'
LOAD_BEARING = (
    'art/hoplite/CARRIER_SKIRMISHER.md', 'art/vanguard/APPROVALS.md',
    'art/vanguard/animation_review/GAME_STATE_CHECKLIST.md',
    'art/vanguard/game_ready_r122/atlas_audit.json',
    'art/vanguard/game_ready_r137/src/UnitsPlugin.cs',
    'art/vanguard/game_ready_r138/install_receipt.json',
    'art/vanguard/game_ready_r139/src/UnitSprites.cs',
    'docs/issues/vanguard-legacy-art-20261012/EVIDENCE.md',
    'tools/art_coverage/evidence/ByzantineUnits-178aedb3.decompiled.excerpt.cs')
_ISSUER = object()


def require(value, message):
    if not value:
        raise RuntimeError(message)


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def ordinary(path):
    path = Path(path)
    require(path.is_absolute() and '..' not in path.parts, 'Coverage requires absolute canonical paths')
    for part in (path, *path.parents):
        info = part.lstat()
        require(not stat.S_ISLNK(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400,
                'Coverage path has reparse ancestry')
    return path


def read(path):
    def pairs(items):
        value = {}
        for k, v in items:
            require(k not in value, 'Duplicate coverage JSON key')
            value[k] = v
        return value
    return json.loads(ordinary(path).read_bytes(), object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(RuntimeError('Nonfinite coverage JSON')))


def identity(path):
    path = ordinary(path); info = path.stat()
    require(stat.S_ISREG(info.st_mode), 'Coverage requires an ordinary file')
    return (digest(path.read_bytes()), info.st_size, info.st_mtime_ns, info.st_ino, info.st_dev)


def required_source_paths(repo, commit):
    """Fixed approved V15 contract plus the complete committed shared gate tree."""
    raw = subprocess.check_output(['git', '-C', str(repo), 'show', commit + ':' + MANIFEST])
    require(digest(raw.replace(b'\r\n', b'\n')) == MANIFEST_SHA,
            'Transport contract cannot change art registrations/approvals/waivers')
    paths = subprocess.check_output(['git', '-C', str(repo), 'ls-tree', '-r', '--name-only',
                                    commit, '--', 'tools/art_coverage'], text=True, encoding='utf-8').splitlines()
    require(GATE in paths and REGISTRY in paths and all(p.startswith('tools/art_coverage/') for p in paths),
            'Complete committed art coverage gate required')
    return set(paths) | set(LOAD_BEARING) | {MANIFEST, REL + '/release/dds_coverage.py'}


def _module(name, stage, plan, relative):
    path = ordinary(stage / 'src' / relative)
    binding = plan.get('sourceBindings', {}).get(relative, {})
    raw = path.read_bytes()
    require(binding.get('exportSHA256') == digest(raw), 'Coverage executable source binding differs')
    module = types.ModuleType(name); module.__file__ = str(path)
    sys.modules[name] = module
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def _real_guard(stage, plan):
    # No callback argument: compile the complete exact exported production guard.
    return _module('_dds_coverage_real_transaction', stage, plan, REL + '/release/transaction.py')


def _construct(*arguments):
    context = DdsCoverageContext.__new__(DdsCoverageContext)
    try:
        context.__init__(_ISSUER, *arguments)
        return context
    except BaseException as first:
        try: context.close(validate=False)
        except BaseException as secondary: first.add_note('Coverage constructor cleanup: ' + str(secondary))
        raise


def create(repo, stage, planfile, baseline, review):
    repo, stage, planfile, baseline, review = map(ordinary, (repo, stage, planfile, baseline, review))
    plan = read(planfile)
    require(type(plan) is dict and plan.get('schema') == 'troop_dds_install_plan/1'
            and plan.get('promotable') is True, 'Coverage needs the actual promotable installation plan')
    own = ordinary(Path(__file__))
    require(own == stage / 'src' / REL / 'release/dds_coverage.py'
            and plan.get('sourceBindings', {}).get(REL + '/release/dds_coverage.py', {}).get('exportSHA256') == digest(own.read_bytes()),
            'Execute exact exported DDS coverage factory')
    guard = _real_guard(stage, plan)
    guard.check_review(review, plan['sourceCommit'], guard.sha(planfile), plan['operationsSHA256'])
    guard.check_source(repo, stage, plan)
    protected, stack = guard.check_assets(stage, plan, baseline)
    gate = _module('_dds_coverage_real_gate', stage, plan, GATE)
    return _construct(repo, stage, planfile, plan, baseline, review, guard, gate, protected, stack)


class DdsCoverageContext:
    def __init__(self, issuer, repo, stage, planfile, plan, baseline, review, guard, gate, protected, stack):
        require(issuer is _ISSUER, 'Only the complete real plan factory issues DDS format context')
        self._issuer, self.repo, self.stage, self.planfile = issuer, repo, stage, planfile
        self.plan, self.baseline, self.review, self.guard, self.gate = copy.deepcopy(plan), baseline, review, guard, gate
        self.protected, self.stack = protected, stack
        self.dds_mode = True
        self._pins = {}
        self._handles = []
        self._kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        self._kernel.CreateFileW.argtypes=[ctypes.c_wchar_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,
                                         ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p]
        self._kernel.CreateFileW.restype=ctypes.c_void_p
        self._kernel.CloseHandle.argtypes=[ctypes.c_void_p]; self._kernel.CloseHandle.restype=ctypes.c_int
        self._original_report = None
        self._original_pages = {}
        self._frames = {}
        mapping_path = guard.secure(stage, plan['conversionMapping']['source'])
        require(guard.sha(mapping_path) == plan['conversionMapping']['sha256'], 'Validated mapping changed before projection')
        self.mapping = read(mapping_path)
        require(self.mapping.get('complete') is True and len(self.mapping['files']) == 983,
                'Coverage requires the complete accepted 983-asset mapping')
        self.rows = {r['target']: copy.deepcopy(r) for r in self.mapping['files'] if r['target'].startswith(ROOT + '/')}
        require(len(self.rows) == 84, 'All84 converted Vanguard assets must have exact bindings')
        self.archives = {r['source'] for r in self.rows.values()}
        self._pin(planfile); self._pin(review); self._pin(mapping_path)
        self._pin(baseline / 'index.json'); self._pin(baseline / 'art-inventory.json'); self._pin(baseline / 'executable-stack.json')
        self._pin(baseline / 'protected-inventory.json')
        self._game = guard.canonical_absolute(read(baseline / 'index.json')['game'])
        for relative in required_source_paths(repo, plan['sourceCommit']):
            require(relative in plan['sourceBindings'], 'Coverage source missing from reviewed plan')
            self._pin(stage / 'src' / relative)
        self.manifest_path = stage / 'src' / MANIFEST
        self.manifest_bytes = self.manifest_path.read_bytes()
        require(digest(self.manifest_bytes.replace(b'\r\n', b'\n')) == MANIFEST_SHA, 'Pinned V15 art contract differs')
        self.registry_bytes = (stage / 'src' / REGISTRY).read_bytes()
        entries = gate.parse_registry(self.registry_bytes, REGISTRY)
        require(entries == [{'unit':'byzantine:vanguard', 'manifest':MANIFEST, 'installRoot':ROOT}],
                'This transport context must not broaden registered art roots')
        history = subprocess.check_output(['git', '-C', str(repo), 'show', HISTORY_COMMIT + ':DESIGN.md'])
        require(digest(history) == HISTORY_SHA, 'Exact committed author quote differs or is unavailable')
        self._history = history
        self._ctx = gate.prepare(self.manifest_path, repo=stage / 'src', game=baseline / 'art',
                                 manifest_bytes=self.manifest_bytes, format_context=self)
        model = self._ctx['raw']['resolutionModel']
        original_stack = read(baseline / 'executable-stack.json')
        require(original_stack.get(UNITS) == model['unitsDllSha256'].lower(), 'Original loader resolution model hash differs')
        aggregate = guard.bound_receipt(stage, plan['evidence']['loader'])
        transform = guard.bound_receipt(stage, aggregate['transform'])
        unit_rows = [r for r in transform['providers'] if r['target'] == UNITS]
        ops = [r for r in plan['operations'] if r['target'] == UNITS]
        require(len(unit_rows) == len(ops) == 1, 'Exactly one Units transform/replacement required')
        unit, op = unit_rows[0], ops[0]
        scope_record = next(r for r in aggregate['scopes'] if r['target'] == UNITS)
        scope = guard.bound_receipt(stage, scope_record)
        require(unit['beforeSHA256'] == original_stack[UNITS] == scope['beforeSHA256']
                and unit['afterSHA256'] == op['after'] == scope['afterSHA256']
                and scope['originalTokensLayoutsApiMetadataResourcesReferencesPreserved'] is True
                and scope['BeforeVersion'] == '0.1.71' and scope['AfterVersion'] == '0.1.72' == op['version'],
                'Exact original/candidate Units version and preserved resolution scope required')
        self.before_loader = {'target':UNITS, 'sha256':unit['beforeSHA256'], 'version':scope['BeforeVersion']}
        self.after_loader = {'target':UNITS, 'sha256':unit['afterSHA256'], 'version':scope['AfterVersion']}
        for item in (plan['evidence']['loader'], aggregate['transform'], scope_record): self._pin(guard.secure(stage, item['source']))
        self._pin(guard.secure(stage / 'bundle', op['source']))
        self._pin(guard.secure(baseline / 'stack', UNITS))
        self._unit_source = op['source']
        for row in self.rows.values():
            require(row['source'][:-4] + '.dds' == row['target'] and row['role'] in ('colour', 'mask'),
                    'Canonical source/color/mask DDS projection required')
        # The original evaluation uses the existing PNG parser/fingerprints without granting a waiver.
        original = self._view(False)
        self._original_report = gate.evaluate_view(self._ctx, baseline / 'art', format_context=original)
        require(self._original_report['exitCode'] in (0, 2)
                and self._original_report['totals']['all']['failing']['unknown'] == 0,
                'Unknown required original slots cannot be authorized by transport')
        for bank in self._original_report['banks']:
            for page in bank['pages']: self._original_pages[(bank['bank'], page['page'])] = copy.deepcopy(page)
        self.assert_unchanged()

    def _pin(self, path):
        path = ordinary(path)
        if path not in self._pins:
            handle=self._kernel.CreateFileW(str(path),0x80000000,1,None,3,0x80,None)
            require(handle not in (None,ctypes.c_void_p(-1).value), 'Coverage immutable read-sharing handle failed')
            self._handles.append(handle)
        current = identity(path)
        require(path not in self._pins or self._pins[path] == current, 'Coverage input changed while capturing')
        self._pins[path] = current

    def _view(self, dds):
        value = copy.copy(self); value.dds_mode = dds
        return value

    def assert_issued(self):
        require(self._issuer is _ISSUER and type(self) is DdsCoverageContext, 'Unissued format context')

    def history_refs(self):
        self.assert_issued()
        require(digest(self._history) == HISTORY_SHA, 'Historical citation snapshot changed')
        return {HISTORY_REF:self._history}

    def assert_for_gate(self, gate_source, game, ctx):
        self.assert_issued()
        require(identity(gate_source)[0] == self.plan['sourceBindings'][GATE]['exportSHA256'], 'Gate executable differs')
        require(Path(game) in (self._game, self.baseline / 'art'), 'Foreign evaluation game/root')
        require(ctx['sha256'].lower() == MANIFEST_SHA and ctx['spec']['installRoot'] == ROOT, 'Format context manifest/root differs')
        self.assert_unchanged()

    def assert_unchanged(self):
        require(all(identity(path) == recorded for path, recorded in self._pins.items()), 'Coverage source/proof input changed')

    def revalidate(self):
        self.assert_unchanged()
        self.guard.check_source(self.repo, self.stage, self.plan)
        protected, stack = self.guard.check_assets(self.stage, self.plan, self.baseline)
        require(protected == self.protected and stack == self.stack, 'Full accepted context changed under lock')
        self.assert_unchanged()

    def prepare(self, manifest_path, repo, game):
        require(Path(manifest_path).relative_to(repo).as_posix() == MANIFEST, 'Foreign manifest in transport scope')
        return self._ctx

    def registry(self):
        self.assert_unchanged(); return self.registry_bytes

    def filter_view(self, view):
        if self.dds_mode:
            for source in self.archives:
                rel = source[len(ROOT)+1:]
                view.files.pop(rel.lower(), None)

    def check_loader(self, game, overrides, phase):
        changes = {t.lower(): Path(p) for t, p in overrides}
        if phase == 'installed':
            expected, path = self.after_loader, self.guard.secure(game, UNITS)
        else:
            require(self.guard.sha(self.guard.secure(game, UNITS)) == self.before_loader['sha256'], 'Live original Units changed')
            expected, path = self.after_loader, changes.get(UNITS.lower())
            require(path is not None and ordinary(path) == self.guard.secure(self.stage / 'bundle', self._unit_source),
                    'Candidate Units overlay is missing or foreign')
        require(self.guard.sha(ordinary(path)) == expected['sha256'], 'Actual Units version-pinned DLL bytes differ')

    def original_bank(self, bank):
        if not bank['present']:
            self._frames[bank['name']]={'sha256':None,'normal':{},'alt':{}}
            return
        target = f'{ROOT}/{bank["rel"]}/frames.tsv'
        path = self.guard.secure(self.baseline / 'art', target)
        self._pin(self.guard.secure(self.baseline/'art',f'{ROOT}/{bank["rel"]}/manifest.json'))
        for page in bank['pages']:
            self._pin(self.guard.secure(self.baseline/'art',f'{ROOT}/{bank["rel"]}/{page["name"]}'))
            self._pin(self.guard.secure(self.baseline/'art',f'{ROOT}/{bank["rel"]}/{page["name"][:-4]}_m.png'))
        self._pin(path)
        self._frames[bank['name']] = {'sha256':self.guard.sha(path), 'normal':dict(bank['normal']), 'alt':dict(bank['alt'])}

    def load_bank(self, gate, view, hasher, name, rel, file, atlas_unit, max_slot):
        label = f'bank {name} ({view.root}/{rel})'
        raw = view.read(f'{rel}/manifest.json'); gate.loader_json_parse(raw.decode('utf-8-sig'))
        doc = gate.load_json(raw, label)
        require(type(doc) is dict and gate._ltext(doc,'schema',label) == gate.ATLAS_SCHEMA
                and gate._ltext(doc,'unit',label) == atlas_unit and gate._ltext(doc,'file',label) == file,
                'DDS bank schema/unit/file differs')
        pages = doc.get('pages'); require(type(pages) is list and pages, 'DDS bank pages required')
        infos, logical_sizes = [], []
        for index, page in enumerate(pages):
            require(page.get('name') == f'page{index}.dds' and page.get('mask') == f'page{index}_m.dds', 'Canonical mapped DDS pair required')
            targets = [f'{ROOT}/{rel}/page{index}.dds', f'{ROOT}/{rel}/page{index}_m.dds']
            require(all(t in self.rows for t in targets), 'DDS page has no complete native conversion binding')
            c, m = [self.rows[t] for t in targets]
            require(c['role'] == 'colour' and m['role'] == 'mask' and m['source'] == c['source'][:-4]+'_m.png'
                    and (c['logicalWidth'],c['logicalHeight']) == (m['logicalWidth'],m['logicalHeight'])
                    and c['width'] == m['width'] == page['width'] and c['height'] == m['height'] == page['height'],
                    'Native source color/mask/logical/physical geometry differs')
            info = {'bank':name,'page':index,'name':page['name']}
            for row, leaf, field in ((c,page['name'],'sha256'),(m,page['mask'],'maskSha256')):
                e = view.get(f'{rel}/{leaf}'); require(e is not None, 'Missing DDS page')
                require(hasher.file(e['path']).lower() == row['newSHA256'] == page[field].lower(), 'DDS bytes changed from accepted native proof')
                # The real factory qualified and pinned these mask rows through full check_assets.
                try:
                    self.guard.check_dds(ordinary(e['path']), row, canonical_mask=row['role'] == 'mask')
                except RuntimeError as error:
                    raise RuntimeError(f'DDS coverage bank {name}, {rel}/{leaf} ({row["role"]}): {error}') from error
                info[field] = row['newSHA256'].upper()
                info['sourceSHA256' if field=='sha256' else 'sourceMaskSHA256'] = row['oldSHA256'].upper()
                info['origin' if field=='sha256' else 'maskOrigin'] = e['origin']
            logical_sizes.append((c['logicalWidth'],c['logicalHeight'])); infos.append(info)
        require(view.get(f'{rel}/page{len(pages)}.dds') is None, 'Extra DDS page outside accepted bank')
        frames = view.read(f'{rel}/frames.tsv'); fingerprint = gate.sha_bytes(frames)
        require(fingerprint == gate._lhash(doc,'framesSha256',label)
                and fingerprint.lower() == self._frames[name]['sha256'], 'Original frame geometry bytes changed')
        normal, alt = gate.parse_frames(frames.decode('utf-8'), logical_sizes, max_slot, label)
        require(len(normal)==gate._lint(doc,'normal',label) and len(alt)==gate._lint(doc,'alternate',label)
                and normal==self._frames[name]['normal'] and alt==self._frames[name]['alt'], 'Original frame slot/page resolution changed')
        counts = gate.Counter(normal.values()) + gate.Counter(alt.values())
        for p in infos: p['frames']=counts.get(p['page'],0)
        return {'name':name,'rel':rel,'present':True,'normal':normal,'alt':alt,'pages':infos,
                'manifestSha256':gate.sha_bytes(raw),'framesSha256':fingerprint,
                'origin':sorted({view.get(f'{rel}/frames.tsv')['origin'],view.get(f'{rel}/manifest.json')['origin']})}

    def inherit_pages(self, banks):
        seen = set()
        for bank in banks:
            for page in bank['pages']:
                key = (bank['name'],page['page']); require(key in self._original_pages, 'New original page identity')
                original = self._original_pages[key]
                require(page['sourceSHA256']==original['sha256'] and page['sourceMaskSHA256']==original['maskSha256']
                        and page['frames']==original['frames'], 'Original provenance pair or referenced count differs')
                page.update({'class':original['class'],'sources':tuple(original['sources']),'via':original['via']})
                seen.add(key)
        require(seen == set(self._original_pages), 'Missing converted original page, including unused unknown pages')

    def descriptor(self, pages, pk, slot, alternate):
        if pk is None: return None
        page = pages[pk]; bank, index = pk
        frames = self._frames[bank]
        require(frames['alt' if alternate else 'normal'].get(slot) == index,
                'Resolved frame selection has no exact original page/geometry')
        return [bank,index,page.get('sourceSHA256',page['sha256']),page.get('sourceMaskSHA256',page['maskSha256']),
                frames['sha256'],slot,alternate]

    def finish(self, report, signature):
        report['retainedSourceResolutionSha256']=signature
        if not self.dds_mode: return
        original = self._original_report
        require(original is not None and signature==original['retainedSourceResolutionSha256'], 'Per-slot original source/geometry resolution changed')
        fields=('totals','totalsByRequest','unrequiredTotals','waiversApplied','interimAcceptancesApplied','stillLegacyOrStock','verdict','exitCode')
        require(all(wire(report[k])==wire(original[k]) for k in fields), 'Strict art classifications/RED counts/waivers changed')
        require(report['totals']['all']['failing']['unknown']==0, 'Required unknown cannot be authorized by transport')
        report['transportPreservation']={'schema':'byz-art-transport-preservation/1','policy':POLICY,'transportVerdict':'PASS',
            'strictArtVerdict':report['verdict'],'strictArtExit':report['exitCode'],'artApprovalGranted':False,
            'originalSourceResolutionSHA256':original['retainedSourceResolutionSha256'],
            'candidateSourceResolutionSHA256':signature,'physicalResolutionSHA256':report['resolutionSha256'],
            'coverageManifestSHA256':MANIFEST_SHA,'conversionMappingSHA256':self.plan['conversionMapping']['sha256'],
            'originalArtBaselineIndexSHA256':self.plan['baselineIndexSHA256'],
            'historicalAuthorCitation':{'reference':HISTORY_REF,'commit':HISTORY_COMMIT,'sha256':HISTORY_SHA},
            'loader':self.after_loader,'perPageClassesPreserved':True,'perSlotResolutionPreserved':True,'strictTotalsPreserved':True}

    def check(self, game, phase, report_dir, expect=None):
        overrides=[] if phase=='installed' else [(r['target'],self.guard.secure(self.stage/'bundle',r['source']))
                    for r in self.plan['operations'] if r['after'] is not None]
        self.assert_unchanged(); self.check_loader(game,overrides,phase)
        results=self.gate.installer_check(self.repo,game,[r['target'] for r in self.plan['operations']],overrides,phase,
                report_dir=report_dir,expect=expect,format_context=self)
        require(len(results)==1 and results[0]['installRoot']==ROOT and results[0]['exit'] in (0,2)
                and results[0]['report'].get('transportPreservation',{}).get('transportVerdict')=='PASS',
                'Complete retained-art transport result required; strict coverage never bypassed silently')
        self.assert_unchanged(); return results

    def hint(self, report):
        require(report.get('transportPreservation',{}).get('transportVerdict')=='PASS', 'Unpreserved transport has no retained-art notice')
        return 'Format transport preserved; strict artwork coverage remains ' + report['verdict'] + '. No new art approval or range supply is granted.'

    def summary(self, *phases):
        results=self.gate.receipt_summary(*phases)
        for row in results:
            row['transportPreservation']='PASS'
            row['strictArtCoverage']=row['verdict']
            row['artApprovalGranted']=False
            row['policy']=POLICY
        return results

    def close(self, validate=True):
        errors=[]
        if validate:
            try: self.assert_unchanged()
            except BaseException as error: errors.append(error)
        for handle in reversed(getattr(self, '_handles', ())):
            if self._kernel.CloseHandle(handle)!=1: errors.append(RuntimeError('Coverage CloseHandle failed'))
        if hasattr(self, '_handles'): self._handles.clear()
        if errors: raise errors[0]
