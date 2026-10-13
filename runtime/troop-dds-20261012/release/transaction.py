"""Exact-path DDS transaction primitives and committed-export promotion guard.

The root session prepares/reviews the plan. This module never discovers extra
install targets, launches the game, changes dependencies, or deletes assets.
"""
import argparse
import ast
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import sys

REL = 'runtime/troop-dds-20261012'
PROVIDERS = {'ByzantinePreview', 'ByzantineUnits', 'ByzantineIconBearerController',
             'ByzantineBorderRiderActions', 'ByzantineTeamHeraldry', 'ByzantineMountedHybrid'}
EXTRA = ('tools/abi/AbiCheck/AbiCheck.csproj', 'tools/abi/AbiCheck/Program.cs',
         'tools/abi/install_abi_migration.py', 'tools/game_install/install_lock.py',
         'runtime/startup-hash-20261012/FastHash.cs', 'runtime/startup-art-20261012/DeferredArt.cs',
         'tools/dependencies/check_script_extender.ps1')
SUFFIXES = ('.cs', '.csproj', '.py', '.md', '.json', '.ps1', '.props', '.targets', '.h', '.cpp')
MANIFEST_SUFFIXES = {'.json', '.tsv', '.sha256'}
RESERVE_BYTES = 1024 * 1024 * 1024
CONVERSION_REPORTS = ('frame-quality.jsonl', 'frame-quality-summary.json',
                      'paired-alpha-quality.jsonl', 'standing-frame-quality.jsonl', 'companion-quality-summary.json')


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8', newline='\n')


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def secure(root, relative):
    root = Path(root)
    r = Path(relative)
    if not relative or r.is_absolute() or r.drive or '..' in r.parts:
        raise RuntimeError('Escaping/empty relative path')
    p = root / r
    if not p.is_relative_to(root):
        raise RuntimeError('Path outside trusted root')
    current = p
    while True:
        try:
            s = current.lstat()
        except FileNotFoundError:
            pass
        else:
            if stat.S_ISLNK(s.st_mode) or getattr(s, 'st_file_attributes', 0) & 0x400:
                raise RuntimeError('Symlink/reparse ancestry refused: ' + str(current))
        if current == root:
            break
        current = current.parent
    return p


def canonical_absolute(value):
    path = Path(value)
    if not path.is_absolute():
        raise RuntimeError('Explicit absolute transaction path required')
    secure(Path(path.anchor), path.relative_to(path.anchor).as_posix())
    return path.resolve()


def file_hash(root, relative):
    p = secure(root, relative)
    if not p.exists():
        return None
    if not p.is_file():
        raise RuntimeError('Non-regular target: ' + relative)
    return sha(p)


def inventory(game):
    result = {}
    for prefix in ('BepInEx/plugins', 'BepInEx/config'):
        root = secure(game, prefix)
        for p in root.rglob('*'):
            relative = p.relative_to(game).as_posix()
            secure(game, relative)
            if p.is_file():
                result[relative] = sha(p)
    return result


def executable_paths(game):
    return {p.relative_to(game).as_posix() for p in game.rglob('*')
            if p.is_file() and p.suffix.lower() in ('.dll', '.exe', '.so', '.dylib')
            and not p.relative_to(game).as_posix().startswith('BepInEx/plugins_archive/')}


def check_stack(game, baseline, expected, substitutions=None):
    substitutions = substitutions or {}
    if executable_paths(game) != set(expected):
        raise RuntimeError('Complete executable/native inventory changed')
    for relative, fingerprint in expected.items():
        if file_hash(baseline / 'stack', relative) != fingerprint:
            raise RuntimeError('Preserved executable stack changed: ' + relative)
        if file_hash(game, relative) != substitutions.get(relative, fingerprint):
            raise RuntimeError('Live executable/native bytes changed: ' + relative)


def check_dds(path, row):
    with path.open('rb') as stream:
        header = stream.read(148)
    if len(header) != 148 or header[:4] != b'DDS ' or struct.unpack_from('<I', header, 4)[0] != 124:
        raise RuntimeError('Malformed DDS header')
    height, width = struct.unpack_from('<II', header, 12)
    mip_count = struct.unpack_from('<I', header, 28)[0]
    if (width < 4 or height < 4 or width > 32768 or height > 32768
            or width % 4 != 0 or height % 4 != 0 or mip_count != 1
            or struct.unpack_from('<I', header, 76)[0] != 32):
        raise RuntimeError('DDS header geometry/mips/pixel format invalid')
    flags = struct.unpack_from('<I', header, 8)[0]
    pixel_flags = struct.unpack_from('<I', header, 80)[0]
    if (flags & 0x81007 != 0x81007 or flags & ~0xA1007 or pixel_flags not in (4, 5)
            or struct.unpack_from('<I', header, 24)[0] not in (0, 1)
            or any(struct.unpack_from('<I', header, n)[0] for n in range(32, 76, 4))
            or any(struct.unpack_from('<I', header, n)[0] for n in range(88, 108, 4))
            or struct.unpack_from('<I', header, 108)[0] != 0x1000
            or any(struct.unpack_from('<I', header, n)[0] for n in range(112, 128, 4))):
        raise RuntimeError('DDS compressed 2D flags/caps/reserved data invalid')
    if header[84:88] != b'DX10':
        raise RuntimeError('DDS must use a reviewed DX10 block format')
    fmt, dimension, misc, array_size, alpha = struct.unpack_from('<IIIII', header, 128)
    formats = {'BC7_UNORM': (98, 16), 'BC3_UNORM': (77, 16), 'BC1_UNORM': (71, 8)}
    if row['format'] not in formats or fmt != formats[row['format']][0] or dimension != 3 or array_size != 1 or misc != 0 or alpha not in (0, 1):
        raise RuntimeError('Unsupported DDS format/dimension/array')
    if row['role'] != 'mask' and row['format'] != 'BC7_UNORM':
        raise RuntimeError('Color/white troop pages require reviewed BC7_UNORM')
    payload = ((width + 3) // 4) * ((height + 3) // 4) * formats[row['format']][1]
    if (width != row['width'] or height != row['height'] or row['payloadBytes'] != payload
            or struct.unpack_from('<I', header, 20)[0] != payload
            or path.stat().st_size != 148 + payload):
        raise RuntimeError('DDS dimensions/payload differ from conversion receipt')


def operation_check(row, protected, art, stack):
    target = row['target']
    parts = Path(target).parts
    if len(parts) < 4 or parts[:2] != ('BepInEx', 'plugins') or parts[2] not in PROVIDERS:
        raise RuntimeError('Target outside owned troop providers')
    if '\\' in target or Path(target).is_absolute() or '..' in parts or ':' in target:
        raise RuntimeError('Noncanonical target path')
    kind, before, after = row['kind'], row['before'], row['after']
    for fingerprint in (before, after):
        if fingerprint is not None and not re.fullmatch('[0-9a-f]{64}', fingerprint):
            raise RuntimeError('Invalid operation SHA256')
    if kind == 'add':
        if before is not None or after is None or target in protected or Path(target).suffix != '.dds':
            raise RuntimeError('Only absent DDS additions are supported')
    elif kind == 'archive':
        if (before is None or after is not None or protected.get(target) != before
                or art.get(target, {}).get('sha256') != before or Path(target).suffix != '.png'
                or row.get('source') is not None):
            raise RuntimeError('Archive must be an exact captured source PNG')
    elif kind == 'replace':
        if before is None or after is None or before == after or protected.get(target) != before:
            raise RuntimeError('Replacement baseline must match captured bytes')
        if Path(target).suffix == '.dll':
            if (stack.get(target) != before or not row.get('version')
                    or len(parts) != 4 or parts[-1] != parts[2] + '.dll'):
                raise RuntimeError('Loader replacement lacks captured DLL/new version')
        elif Path(target).suffix not in MANIFEST_SUFFIXES or art.get(target, {}).get('sha256') != before:
            raise RuntimeError('Only exact loader/metadata replacements are supported')
    else:
        raise RuntimeError('Unknown install operation')
    if kind != 'archive' and (not row.get('source') or row['source'] != target):
        raise RuntimeError('Candidate source must equal its canonical bundle target')
    if kind == 'archive' and any('portrait' in p.lower() or p.lower() in ('ui', 'icons') for p in parts):
        raise RuntimeError('Portrait/UI PNGs are protected')


def check_assets(stage, plan, baseline):
    if plan.get('schema') != 'troop_dds_install_plan/1' or plan.get('promotable') is not True:
        raise RuntimeError('A committed promotable DDS plan is required')
    if not re.fullmatch('[0-9a-f]{40}', plan.get('sourceCommit', '')):
        raise RuntimeError('Plan requires exact committed source')
    index = read(baseline / 'index.json')
    if (index.get('complete') is not True or sha(baseline / 'index.json') != plan['baselineIndexSHA256']
            or index.get('schema') != 'troop_dds_baseline/1'):
        raise RuntimeError('Immutable baseline index differs/incomplete')
    for filename, key in (('protected-inventory.json', 'protectedInventorySHA256'),
                          ('art-inventory.json', 'artInventorySHA256'),
                          ('executable-stack.json', 'executableStackSHA256')):
        if sha(baseline / filename) != index[key]:
            raise RuntimeError('Baseline member inventory changed')
    protected, art, stack = (read(baseline / n) for n in
        ('protected-inventory.json', 'art-inventory.json', 'executable-stack.json'))
    rows = plan['operations']
    if (not rows or rows != sorted(rows, key=lambda r: r['target'])
            or len({r['target'].casefold() for r in rows}) != len(rows)
            or digest(rows) != plan['operationsSHA256']):
        raise RuntimeError('Operations not unique/canonical/bound')
    for row in rows:
        operation_check(row, protected, art, stack)
        if row['before'] is not None:
            prefix = 'stack' if Path(row['target']).suffix == '.dll' else 'art'
            if file_hash(baseline / prefix, row['target']) != row['before']:
                raise RuntimeError('Captured owned baseline changed')
        if row['after'] is not None and file_hash(stage / 'bundle', row['source']) != row['after']:
            raise RuntimeError('Candidate file hash changed')
    expected_files = {r['source'] for r in rows if r['after'] is not None}
    actual_files = {p.relative_to(stage / 'bundle').as_posix() for p in (stage / 'bundle').rglob('*') if p.is_file()}
    for relative in actual_files:
        secure(stage / 'bundle', relative)
    if actual_files != expected_files:
        raise RuntimeError('Bundle contains undeclared/missing files')
    mapping_path = secure(stage, plan['conversionMapping']['source'])
    if sha(mapping_path) != plan['conversionMapping']['sha256']:
        raise RuntimeError('Conversion mapping changed')
    mapping = read(mapping_path)
    if mapping.get('schema') != 'troop_dds_conversion/1' or mapping.get('complete') is not True:
        raise RuntimeError('Unknown/incomplete conversion mapping')
    for name, failure_key in (('quality', 'failedFrameCount'), ('companionQuality', 'failedCount')):
        quality = mapping.get(name, {})
        if quality.get('passed') is not True or quality.get(failure_key) != 0 or quality.get('failures') != []:
            raise RuntimeError('Complete frame/matte/companion fidelity gate failed or missing')
    gates = mapping.get('gateSettings')
    if not isinstance(gates, dict) or not gates or mapping.get('gateSettingsSHA256') != digest(gates):
        raise RuntimeError('Conversion quality gate settings hash differs')
    if mapping['quality'].get('limits') != gates.get('limits'):
        raise RuntimeError('Frame quality limits differ from bound settings')
    if gates != committed_gate_settings(stage / 'src'):
        raise RuntimeError('Conversion quality thresholds differ from committed gate source')
    if mapping.get('encoder') != read(stage / 'src' / REL / 'conversion/encoder-pin.json'):
        raise RuntimeError('Conversion encoder differs from committed official pin')
    census = read(stage / 'src' / REL / 'design/ASSET_CENSUS.json')
    registry_audit = read(stage / 'src' / REL / 'design/MANIFEST_REGISTRY_AUDIT.json')
    if (census['baselineIndexSha256'] != plan['baselineIndexSHA256']
            or census['allAssetsMatchCapturedBaseline'] is not True
            or registry_audit['baselineIndexSha256'] != plan['baselineIndexSHA256']
            or registry_audit['failures'] != []):
        raise RuntimeError('Committed scope census/registry audit differs or failed')
    scope = {r['path']: r for r in census['assets']}
    if {r['source'] for r in mapping['files']} != set(scope):
        raise RuntimeError('Converted PNG set differs from committed complete scope')
    by_target = {r['target']: r for r in rows}
    if len({r['source'] for r in mapping['files']}) != len(mapping['files']):
        raise RuntimeError('Duplicate converted PNG source')
    required_archives, required_adds = set(), set()
    for item in mapping['files']:
        source, target = item['source'], item['target']
        if (source not in art or Path(source).suffix != '.png' or Path(target).suffix != '.dds'
                or Path(source).with_suffix('.dds').as_posix() != target
                or item['oldSHA256'] != art[source]['sha256']
                or item['logicalWidth'] != art[source]['width']
                or item['logicalHeight'] != art[source]['height']
                or item['width'] != ((item['logicalWidth'] + 3) // 4) * 4
                or item['height'] != ((item['logicalHeight'] + 3) // 4) * 4):
            raise RuntimeError('DDS mapping differs from captured source/dimensions')
        if item['role'] != scope[source]['role'] or item['oldSHA256'] != scope[source]['sha256']:
            raise RuntimeError('Conversion role/source differs from committed census')
        if item['role'] == 'mask':
            if item['format'] == 'BC1_UNORM' and scope[source]['fractionalAlphaPixels'] != 0:
                raise RuntimeError('BC1 mask cannot discard captured fractional alpha')
            if item['format'] == 'BC7_UNORM':
                check_mask_exception(stage, item, gates)
        if (by_target.get(source, {}).get('kind') != 'archive'
                or by_target.get(target, {}).get('kind') != 'add'
                or by_target[source]['before'] != item['oldSHA256']
                or by_target[target]['after'] != item['newSHA256']):
            raise RuntimeError('Every DDS must pair with exact archived source PNG')
        check_dds(secure(stage / 'bundle', target), item)
        required_archives.add(source)
        required_adds.add(target)
    if ({r['target'] for r in rows if r['kind'] == 'archive'} != required_archives
            or {r['target'] for r in rows if r['kind'] == 'add'} != required_adds):
        raise RuntimeError('DDS/archive operation set differs from complete mapping')
    metadata_targets = set()
    for item in mapping['metadata']:
        r = by_target.get(item['target'], {})
        if (item['source'] != item['target'] or r.get('kind') != 'replace'
                or r.get('before') != item['oldSHA256'] or r.get('after') != item['newSHA256']):
            raise RuntimeError('Metadata operation differs from conversion mapping')
        metadata_targets.add(item['target'])
    if {r['target'] for r in rows if r['kind'] == 'replace' and Path(r['target']).suffix != '.dll'} != metadata_targets:
        raise RuntimeError('Metadata replacement set differs')
    if len(metadata_targets) != len(mapping['metadata']):
        raise RuntimeError('Duplicate metadata mapping rows')
    required_metadata = {r['path'] for r in registry_audit['manifests'] + registry_audit['hashInventories']}
    required_metadata.update(r['path'] for r in registry_audit['heraldryRegistries']
                             if Path(r['path']).name != 'standing-frames.tsv')
    if metadata_targets != required_metadata:
        raise RuntimeError('Changed metadata set differs from committed registry audit')
    check_conversion_reports(stage, plan, mapping, registry_audit, baseline, art)
    if set(plan['evidence']) != {'conversion', 'loader', 'measurement', 'maskChannels'}:
        raise RuntimeError('Named conversion/loader/measurement/mask-channel receipts required')
    for name, evidence in plan['evidence'].items():
        path = secure(stage, evidence['source'])
        if sha(path) != evidence['sha256']:
            raise RuntimeError('Candidate ' + name + ' receipt changed/failed')
    if plan['evidence']['conversion'] != plan['conversionMapping']:
        raise RuntimeError('Conversion evidence must be the exact complete mapping')
    check_mask_channels(stage, plan, mapping, baseline, art)
    check_loader_evidence(stage, plan, by_target, stack, baseline, art)
    measurement = read(secure(stage, plan['evidence']['measurement']['source']))
    totals = measurement.get('totals', {})
    if (measurement.get('schema') != 'troop_dds_offline_measurement/1' or measurement.get('passed') is not True
            or totals.get('baseline_index_sha256') != plan['baselineIndexSHA256']
            or totals.get('mapping_sha256') != plan['conversionMapping']['sha256']
            or totals.get('files') != len(mapping['files'])
            or totals.get('source_png_disk_bytes') != sum(art[r['source']]['bytes'] for r in mapping['files'])
            or totals.get('candidate_dds_disk_bytes') != sum(148 + r['payloadBytes'] for r in mapping['files'])
            or totals.get('compressed_base_level_bytes_if_all_mapped_pages_loaded') != sum(r['payloadBytes'] for r in mapping['files'])
            or measurement.get('game_started_or_controlled') is not False
            or measurement.get('live_acceptance') != 'PENDING'):
        raise RuntimeError('Offline measurement evidence differs from exact candidate/accounting boundary')
    for key, name in (('measurement_script_sha256', 'measure.py'),
                      ('measurement_program_source_sha256', 'Program.cs'),
                      ('measurement_project_source_sha256', 'ParserBench.csproj')):
        if measurement.get('inputs', {}).get(key) != sha(stage / 'src' / REL / 'measurement' / name):
            raise RuntimeError('Offline measurement source differs from committed export')
    return protected, stack


def literal_assignment(path, name, replacements=None):
    tree = ast.parse(path.read_text(encoding='utf-8-sig'))
    values = [node.value for node in tree.body if isinstance(node, ast.Assign)
              and any(isinstance(target, ast.Name) and target.id == name for target in node.targets)]
    if len(values) != 1:
        raise RuntimeError('One explicit committed quality gate assignment required')
    class Replace(ast.NodeTransformer):
        def visit_Name(self, node):
            if replacements is not None and node.id in replacements:
                return ast.parse(repr(replacements[node.id]), mode='eval').body
            return node
    return ast.literal_eval(Replace().visit(values[0]))


def committed_gate_settings(frozen):
    limits = literal_assignment(frozen / REL / 'conversion/quality.py', 'LIMITS')
    return literal_assignment(frozen / REL / 'conversion/pipeline.py', 'GATE_SETTINGS', {'LIMITS': limits})


def check_conversion_reports(stage, plan, mapping, registry, baseline, art):
    reports = plan.get('conversionReports', {})
    if set(reports) != set(CONVERSION_REPORTS):
        raise RuntimeError('Every actual frame/matte/paired/standing quality report must be bound')
    for name, row in reports.items():
        path = secure(stage, row['source'])
        if sha(path) != row['sha256']:
            raise RuntimeError('Conversion quality report bytes differ')
    if (read(secure(stage, reports['frame-quality-summary.json']['source'])) != mapping['quality']
            or read(secure(stage, reports['companion-quality-summary.json']['source'])) != mapping['companionQuality']):
        raise RuntimeError('Conversion quality summaries differ from exact mapping')
    expected_frames = set()
    frame_header = 'slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu'
    for relative, row in art.items():
        if Path(relative).name != 'frames.tsv':
            continue
        path = secure(baseline / 'art', relative)
        if sha(path) != row['sha256']:
            raise RuntimeError('Captured complete frame table changed')
        lines = path.read_text(encoding='utf-8-sig').splitlines()
        if not lines or lines[0] != frame_header:
            raise RuntimeError('Captured complete frame table header differs')
        bank = Path(relative).parent.as_posix()
        for line in lines[1:]:
            if not line:
                continue
            fields = line.split('\t')
            if len(fields) != 10:
                raise RuntimeError('Captured frame row differs')
            identity = (bank, int(fields[2]), int(fields[0]), int(fields[1]))
            if identity in expected_frames:
                raise RuntimeError('Duplicate captured frame identity')
            expected_frames.add(identity)
    registry_counts = {Path(r['path']).name: r['records'] for r in registry['heraldryRegistries']}
    heraldry = 'BepInEx/plugins/ByzantineTeamHeraldry/'
    expected_standing, expected_pairs = set(), set()
    colour_by_hash = {r['oldSHA256']: r['source'] for r in mapping['files'] if r['role'] == 'colour'}
    for filename in ('standing-frames.tsv', 'pairs.tsv'):
        relative = heraldry + filename
        if relative not in art:
            if registry_counts.get(filename, 0):
                raise RuntimeError('Captured heraldry frame/pair registry missing')
            continue
        path = secure(baseline / 'art', relative)
        if sha(path) != art[relative]['sha256']:
            raise RuntimeError('Captured heraldry frame/pair registry changed')
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            if not line or line.startswith('#'):
                continue
            fields = line.split('\t')
            if filename == 'standing-frames.tsv':
                if len(fields) != 8:
                    raise RuntimeError('Captured standing frame registry schema differs')
                identity = (fields[0], int(fields[1]))
                identities = expected_standing
            else:
                if len(fields) != 3 or fields[0].lower() not in colour_by_hash:
                    raise RuntimeError('Captured paired-alpha registry schema/source differs')
                identity = (colour_by_hash[fields[0].lower()], heraldry + fields[1])
                identities = expected_pairs
            if identity in identities:
                raise RuntimeError('Duplicate captured heraldry quality identity')
            identities.add(identity)
    expected = {'frame-quality.jsonl': (mapping['quality']['frameCount'], len(expected_frames)),
                'paired-alpha-quality.jsonl': (mapping['companionQuality']['pairCount'], registry_counts.get('pairs.tsv', 0)),
                'standing-frame-quality.jsonl': (mapping['companionQuality']['standingFacingCount'], registry_counts.get('standing-frames.tsv', 0))}
    for name, (mapped_count, scope_count) in expected.items():
        count, frame_ids = 0, set()
        with secure(stage, reports[name]['source']).open(encoding='utf-8') as stream:
            for line in stream:
                result = json.loads(line)
                if result.get('passed') is not True or any(r.get('passed') is not True for r in result.get('whiteFrames', [])):
                    raise RuntimeError('Actual frame/matte/companion quality report has a failed result')
                if name == 'frame-quality.jsonl':
                    identity = (result['bank'], result['page'], result['slot'], result['alternate'])
                    if identity in frame_ids:
                        raise RuntimeError('Duplicate conversion frame quality identity')
                    frame_ids.add(identity)
                if name == 'paired-alpha-quality.jsonl':
                    identity = (result['normal'], result['white'])
                    if identity in frame_ids:
                        raise RuntimeError('Duplicate paired-alpha quality identity')
                    frame_ids.add(identity)
                    white = result.get('whiteFrames', [])
                    if len(white) != 8 or {r['facing'] for r in white} != set(range(8)):
                        raise RuntimeError('White companion quality must cover all eight original facings')
                if name == 'standing-frame-quality.jsonl':
                    identity = (result['bank'], result['facing'])
                    if identity in frame_ids:
                        raise RuntimeError('Duplicate standing-frame quality identity')
                    frame_ids.add(identity)
                count += 1
        if count != mapped_count or count != scope_count:
            raise RuntimeError('Quality report coverage differs from complete committed frame/companion scope')
        if name == 'frame-quality.jsonl' and frame_ids != expected_frames:
            raise RuntimeError('Quality frame identities differ from every complete captured bank')
        if name == 'paired-alpha-quality.jsonl' and frame_ids != expected_pairs:
            raise RuntimeError('Paired-alpha quality identities differ from captured registries')
        if name == 'standing-frame-quality.jsonl' and frame_ids != expected_standing:
            raise RuntimeError('Standing-frame quality identities differ from captured registry')


def bound_receipt(stage, row):
    path = secure(stage, row['source'])
    if sha(path) != row['sha256']:
        raise RuntimeError('Loader subordinate receipt hash differs')
    return read(path)


def check_mask_channels(stage, plan, mapping, baseline, art):
    row = plan['evidence']['maskChannels']
    receipt = bound_receipt(stage, row)
    if (receipt.get('schema') != 'troop_dds_mask_channels/1' or receipt.get('passed') is not True
            or receipt.get('failedCount') != 0 or receipt.get('failureTypes') != {} or receipt.get('firstFailures') != []
            or any(receipt.get(k) is not False for k in ('rawReportsRecomputed', 'imagesChanged', 'actualShaderExecuted',
                      'nativeGameExecuted', 'physicalMemoryOrDiskIOMeasured'))):
        raise RuntimeError('Passing supplemental mask-channel receipt with exact offline boundary required')
    paths = {'map': secure(stage, plan['conversionMapping']['source']),
             'rawFrames': secure(stage, plan['conversionReports']['frame-quality.jsonl']['source']),
             'rawStanding': secure(stage, plan['conversionReports']['standing-frame-quality.jsonl']['source']),
             'baselineIndex': baseline / 'index.json',
             'frozenQualitySource': stage / 'src' / REL / 'conversion/quality.py'}
    bindings = {k: {'sha256': sha(p), 'bytes': p.stat().st_size} for k, p in paths.items()}
    bindings.update({k: {'sha256': sha(stage / 'src' / REL / p)} for k, p in
                     (('supplementalSource', 'conversion/mask_channels.py'), ('committedCensus', 'design/ASSET_CENSUS.json'))})
    if receipt.get('bindings') != bindings:
        raise RuntimeError('Supplemental mask-channel inputs differ from exact committed/candidate report bytes')
    limits = mapping['gateSettings']['limits']
    thresholds = {'visibleWeightedBlueAlpha': {'mae': limits['weightedMaskMae'], 'p99': limits['weightedMaskP99']},
                  'maskPageRawAlpha': {'max': limits['alphaMax'], 'mae': limits['alphaMae'], 'p99': limits['alphaP99']}}
    if receipt.get('thresholds') != thresholds:
        raise RuntimeError('Supplemental mask-channel limits differ from original strict gates')
    frames, frame_tables, standing, standing_tables = {}, {}, {}, {}
    for name, item in sorted(art.items()):
        if Path(name).name != 'frames.tsv':
            continue
        frame_tables[name] = item['sha256']
        entries, bank = {}, Path(name).parent.as_posix()
        for line in secure(baseline / 'art', name).read_text(encoding='utf-8-sig').splitlines()[1:]:
            if line:
                fields = line.split('\t')
                identity = int(fields[2]), int(fields[0]), int(fields[1])
                entries[identity] = int(fields[5]) * int(fields[6]), bank + '/page' + str(identity[0]) + '_m.png'
        frames[bank] = entries
    heraldry = 'BepInEx/plugins/ByzantineTeamHeraldry/'
    pages = {}
    for filename in ('standing-pages.tsv', 'standing-frames.tsv'):
        name = heraldry + filename
        if name not in art:
            continue
        standing_tables[name] = art[name]['sha256']
        for line in secure(baseline / 'art', name).read_text(encoding='utf-8-sig').splitlines():
            if not line or line.startswith('#'):
                continue
            fields = line.split('\t')
            if filename == 'standing-pages.tsv':
                pages[fields[0]] = heraldry + fields[3]
            else:
                standing[(fields[0], int(fields[1]))] = int(fields[4]) * int(fields[5]), pages[fields[0]]
    identity = hashlib.sha256()
    for bank, entries in sorted(frames.items()):
        for key, value in sorted(entries.items()):
            identity.update((json.dumps(['frame', bank, *key, *value], separators=(',', ':')) + '\n').encode())
    for key, value in sorted(standing.items()):
        identity.update((json.dumps(['standing', *key, *value], separators=(',', ':')) + '\n').encode())
    masks = [r for r in mapping['files'] if r['role'] == 'mask']
    coverage = {'frames': sum(len(r) for r in frames.values()), 'standingFacings': len(standing), 'maskPages': len(masks),
                'expectedIdentitySHA256': identity.hexdigest(), 'allExpectedIdentitiesConsumedExactlyOnce': True,
                'frameTables': frame_tables, 'standingTables': standing_tables}
    if receipt.get('coverage') != coverage:
        raise RuntimeError('Supplemental mask-channel coverage differs from every captured original identity/table')
    expected_masks = {}
    for item in masks:
        old, new = secure(baseline / 'art', item['source']), secure(stage / 'bundle', item['target'])
        expected_masks[item['source']] = {'original': {'sha256': item['oldSHA256'], 'bytes': old.stat().st_size},
                                         'candidate': {'sha256': item['newSHA256'], 'bytes': new.stat().st_size}}
    if receipt.get('maskBindings') != expected_masks:
        raise RuntimeError('Supplemental mask-channel page bytes differ from actual mapping/candidate')
    failure_path = secure(secure(stage, row['source']).parent, receipt['failureEvidence']['source'])
    if failure_path.stat().st_size != 0 or sha(failure_path) != receipt['failureEvidence']['sha256']:
        raise RuntimeError('Supplemental mask-channel failure evidence is nonempty or changed')


def check_loader_evidence(stage, plan, by_target, stack, baseline, art):
    aggregate = bound_receipt(stage, plan['evidence']['loader'])
    if (aggregate.get('schema') != 'troop_dds_loader_release_evidence/1'
            or aggregate.get('sourceCommit') != plan['sourceCommit']
            or aggregate.get('baselineIndexSHA256') != plan['baselineIndexSHA256']
            or aggregate.get('conversionMappingSHA256') != plan['conversionMapping']['sha256']
            or aggregate.get('operationsSHA256') != plan['operationsSHA256']
            or aggregate.get('liveAcceptance') != 'PENDING'
            or aggregate.get('nativeGameExecution') is not False):
        raise RuntimeError('Loader aggregate is not bound to exact source/plan/offline boundary')
    transform = bound_receipt(stage, aggregate['transform'])
    if (transform.get('schema') != 'troop_dds_transform_release/1' or transform.get('mode') != 'build'
            or transform.get('deployable') is not True
            or transform.get('baselineIndexSHA256') != plan['baselineIndexSHA256']
            or transform.get('assetContractSHA256') != plan['conversionMapping']['sha256']):
        raise RuntimeError('Exact loader transform build receipt required')
    required_inputs = {p for p in plan['sourceBindings'] if
                       (p.startswith(REL + '/transform/') and Path(p).suffix in ('.cs', '.csproj', '.py'))
                       or (p.startswith(REL + '/loader/') and Path(p).parent.as_posix() == REL + '/loader' and Path(p).suffix == '.cs')}
    required_inputs.add('runtime/startup-hash-20261012/FastHash.cs')
    if set(transform.get('sourceHashes', {})) != required_inputs:
        raise RuntimeError('Complete committed transform/helper input hash set differs')
    for relative, fingerprint in transform['sourceHashes'].items():
        if relative not in plan['sourceBindings'] or sha(secure(stage / 'src', relative)) != fingerprint:
            raise RuntimeError('Transform build source differs from frozen committed source')
    dll_rows = {k: r for k, r in by_target.items() if Path(k).suffix == '.dll'}
    provider_rows = {r['target']: r for r in transform['providers']}
    if not dll_rows or len(provider_rows) != len(transform['providers']) or set(provider_rows) != set(dll_rows):
        raise RuntimeError('Transform candidate DLL set differs from exact operations')
    for target, row in dll_rows.items():
        provider = provider_rows[target]
        if provider['beforeSHA256'] != row['before'] or provider['afterSHA256'] != row['after']:
            raise RuntimeError('Transform candidate DLL hashes differ')
    scopes = {r['target']: r for r in aggregate['scopes']}
    if len(scopes) != len(aggregate['scopes']) or set(scopes) != set(dll_rows):
        raise RuntimeError('Exact per-provider transform scope receipts required')
    for target, row in scopes.items():
        scope = bound_receipt(stage, row)
        provider = provider_rows[target]
        if (row['sha256'] != provider['scopeSHA256']
                or scope.get('schema') != 'troop_dds_transform_scope/1' or scope.get('result') != 'PASS'
                or scope.get('beforeSHA256') != provider['beforeSHA256']
                or scope.get('afterSHA256') != provider['afterSHA256']
                or scope.get('helperSHA256') != provider['helperSHA256']
                or scope.get('recipeSHA256') != provider['recipeSHA256']
                or scope.get('AssetContractSHA256') != plan['conversionMapping']['sha256']
                or scope.get('AfterVersion') != dll_rows[target]['version']
                or scope.get('originalTokensLayoutsApiMetadataResourcesReferencesPreserved') is not True
                or scope.get('originalStaticInitializersAndNativeHooksPreserved') is not True
                or scope.get('exactInjectedAndReusedSourceVerified') is not True):
            raise RuntimeError('Provider transform scope differs from exact reviewed candidate')
    adapter = bound_receipt(stage, aggregate['adapter'])
    if (adapter.get('schema') != 'troop_dds_loader_checks/1' or adapter.get('passed') is not True
            or adapter.get('actual_helper_source_compiled') is not True
            or adapter.get('exact_se_reference_compile') is not True
            or adapter.get('source_adapter_fixture') is not True
            or adapter.get('installed_transform_coverage') is not False
            or adapter.get('stack', {}).get('se_sha256') != stack['BepInEx/plugins/000shcdese/SHCDESE.dll']):
        raise RuntimeError('Actual loader adapter checks/boundaries failed or changed')
    expected_adapter = {p[len(REL + '/loader/'):] for p in plan['sourceBindings'] if p.startswith(REL + '/loader/')}
    if set(adapter.get('inputs', {})) != expected_adapter:
        raise RuntimeError('Complete loader adapter input hash set differs')
    for relative, fingerprint in adapter['inputs'].items():
        path = REL + '/loader/' + relative
        if path not in plan['sourceBindings'] or sha(secure(stage / 'src', path)) != fingerprint:
            raise RuntimeError('Loader adapter source differs from frozen committed source')
    for key, path in (('deferred_art_source_sha256', EXTRA[-2]), ('fast_hash_source_sha256', EXTRA[-3])):
        if adapter.get(key) != sha(secure(stage / 'src', path)):
            raise RuntimeError('External loader fixture source differs')
    check_entrypoint_evidence(stage, plan, aggregate['entrypoints'], dll_rows)
    check_corpus_evidence(stage, plan, aggregate['corpus'], by_target, baseline, art)
    required_claims = {'exactTransformScopes', 'loaderAdapterChecks', 'productionFiveProviderEntryPoints', 'completeMetadataCorpus'}
    if set(aggregate.get('claims', {})) != required_claims or any(v is not True for v in aggregate['claims'].values()):
        raise RuntimeError('Explicit loader evidence claims missing/failed')


def check_entrypoint_evidence(stage, plan, binding, dll_rows):
    combined = bound_receipt(stage, binding)
    if (combined.get('schema') != 'troop_dds_actual_entrypoint_checks/1' or combined.get('passed') is not True
            or combined.get('source_and_module_identities_stable') is not True):
        raise RuntimeError('Combined actual five-provider entrypoint receipt required')
    providers = {'ByzantinePreview', 'ByzantineUnits', 'ByzantineBorderRiderActions',
                 'ByzantineIconBearerController', 'ByzantineTeamHeraldry'}
    expected_inputs = {p[len(REL + '/fixtures/'):] for p in plan['sourceBindings'] if p.startswith(REL + '/fixtures/')}
    if not expected_inputs or set(combined.get('source_inputs', {})) != expected_inputs:
        raise RuntimeError('Complete committed actual-entrypoint fixture input set differs')
    for name, fingerprint in combined['source_inputs'].items():
        if sha(secure(stage / 'src', REL + '/fixtures/' + name)) != fingerprint:
            raise RuntimeError('Actual entrypoint fixture source differs from committed export')
    expected_runs = {(p, outcome) for p in providers for outcome in ('original-red', 'candidate-green')}
    expected_runs.add(('ByzantineBorderRiderActions', 'material-order-original-red'))
    actual_runs = {(r['provider'], r['outcome']) for r in combined['runs']}
    if actual_runs != expected_runs or len(actual_runs) != len(combined['runs']):
        raise RuntimeError('Every changed provider needs exactly its captured RED and shipping GREEN')
    if {Path(p).stem for p in dll_rows} != providers:
        raise RuntimeError('Actual fixture/DLL provider scope differs')
    receipt_root = secure(stage, binding['source']).parent
    for run in combined['runs']:
        green = run['outcome'] == 'candidate-green'
        material_red = run['outcome'] == 'material-order-original-red'
        target = 'BepInEx/plugins/' + run['provider'] + '/' + run['provider'] + '.dll'
        fingerprint = dll_rows[target]['after' if green else 'before']
        if (run.get('target') != target or run.get('input_sha256') != fingerprint
                or run.get('passed') is not True or run.get('expected_red') is not (not green)
                or (green and (run.get('checks', 0) <= 0 or run.get('final_live_owned_stub_resources') != 0))
                or (material_red and run.get('final_live_owned_stub_resources') != 1)):
            raise RuntimeError('Actual provider run does not bind exact RED/GREEN candidate identity')
        entry_path = secure(receipt_root, run['report'])
        if sha(entry_path) != run['report_sha256']:
            raise RuntimeError('Actual provider detailed report hash differs')
        entry = read(entry_path)
        if (entry.get('schema') != 'troop_dds_actual_entrypoint_clr_fixture/1'
                or entry.get('provider') != run['provider'] or entry.get('passed') is not True
                or entry.get('candidate') is not green or entry.get('expectedRed') is not (not green)
                or entry.get('inputSha256') != fingerprint
                or entry.get('fixtureHostPlatform', {}).get('CapturedPlatformAssembliesLoaded') is not False
                or any(entry.get(k) is not False for k in ('loaderBodyReplacedByFixture', 'parserBodyReplacedByFixture',
                           'getterBodyReplacedByFixture', 'previewReleaseBodyReplacedByFixture'))
                or (green and (entry.get('demandLoaded') is not True or entry.get('behaviorPassed') is not True
                               or entry.get('finalBoundarySnapshot', {}).get('Live') != 0))):
            raise RuntimeError('Actual production entrypoint detailed fixture failed or boundary differs')
        if green and (len(entry.get('checks', [])) != run['checks'] or any(c.get('passed') is not True for c in entry['checks'])):
            raise RuntimeError('Actual provider detailed GREEN checks missing/failed')
        if material_red and (entry.get('materialGapRed') is not True or entry.get('finalBoundarySnapshot', {}).get('Live') != 1):
            raise RuntimeError('Captured Border material-order regression RED witness differs')


def check_corpus_evidence(stage, plan, binding, by_target, baseline, art):
    """Bind the declared metadata corpus without promoting fixture timing to live evidence."""
    combined = bound_receipt(stage, binding)
    if (combined.get('schema') != 'troop_dds_metadata_corpus_checks/1' or combined.get('passed') is not True
            or combined.get('baseline_index_sha256') != plan['baselineIndexSHA256']
            or combined.get('mapping_sha256') != plan['conversionMapping']['sha256']
            or combined.get('full_file_hash_length_and_independent_digest_checks_passed') is not True
            or combined.get('source_and_module_identities_stable') is not True):
        raise RuntimeError('Complete exact-candidate metadata corpus receipt required')
    expected_inputs = {p[len(REL + '/fixtures/'):] for p in plan['sourceBindings'] if p.startswith(REL + '/fixtures/')}
    if not expected_inputs or set(combined.get('source_inputs', {})) != expected_inputs:
        raise RuntimeError('Complete committed corpus fixture input set differs')
    for name, fingerprint in combined['source_inputs'].items():
        if sha(secure(stage / 'src', REL + '/fixtures/' + name)) != fingerprint:
            raise RuntimeError('Corpus fixture source differs from committed export')
    bank_counts = {'ByzantinePreview': 123, 'ByzantineUnits': 34}
    expected_runs = {(p, o, n) for p in bank_counts for o in ('original', 'candidate') for n in range(4)}
    actual_runs = {(r['provider'], r['outcome'], r['sample']) for r in combined['runs']}
    if len(combined['runs']) != 16 or actual_runs != expected_runs:
        raise RuntimeError('Corpus requires one uncontrolled and three warm-requested serial samples per provider/candidate')
    receipt_root = secure(stage, binding['source']).parent
    coverage, trace, visited = {}, {}, {'original': set(), 'candidate': set()}
    assets = combined.get('asset_inputs', {})
    if set(assets) != set(visited):
        raise RuntimeError('Corpus must bind every visited original and candidate asset')
    count_fields = ('file_opens', 'read_calls', 'returned_bytes', 'full_byte_array_reads', 'hash_calls', 'hashed_bytes')
    for run in combined['runs']:
        provider, outcome, sample = run['provider'], run['outcome'], run['sample']
        target = 'BepInEx/plugins/' + provider + '/' + provider + '.dll'
        fingerprint = by_target[target]['after' if outcome == 'candidate' else 'before']
        if (run.get('target') != target or run.get('input_sha256') != fingerprint or run.get('passed') is not True
                or run.get('coverage_banks') != bank_counts[provider]
                or run.get('cache_request') != ('uncontrolled' if sample == 0 else 'warm-requested')):
            raise RuntimeError('Corpus sample identity/coverage/cache declaration differs')
        detail_path = secure(receipt_root, run['report'])
        if sha(detail_path) != run['report_sha256']:
            raise RuntimeError('Corpus detailed report hash differs')
        report = read(detail_path)
        if (report.get('schema') != 'troop_dds_metadata_corpus_run/1' or report.get('passed') is not True
                or report.get('trace_observation_controls_passed') is not True
                or report.get('provider') != provider or report.get('input_sha256') != fingerprint
                or report.get('host_platform', {}).get('captured_platform_assemblies_loaded') is not False
                or any(report.get('native_boundary_snapshot', {}).get(k) != 0 for k in ('Textures', 'Materials', 'Sprites', 'Decodes', 'Live'))
                or any(report.get(k) != run.get(k) for k in ('elapsed_us', 'trace_totals', 'memory'))):
            raise RuntimeError('Corpus detailed candidate identity, accounting or no-art boundary differs')
        banks = report.get('coverage', [])
        if len(banks) != bank_counts[provider] or [r.get('order') for r in banks] != list(range(len(banks))):
            raise RuntimeError('Corpus complete ordered bank coverage differs')
        signature = digest(banks)
        if provider in coverage and coverage[provider] != signature:
            raise RuntimeError('Corpus original/candidate metadata counts, aliases or call order differ')
        coverage[provider] = signature
        totals, visits = report['trace_totals'], report.get('file_hash_visits', [])
        if (not visits or totals.get('algorithms') != ['ByzantineStartupHash.WindowsSha256']
                or totals.get('unique_paths') != len({v['path'] for v in visits})
                or len({(v['path'], v['entrypoint']) for v in visits}) != len(visits)):
            raise RuntimeError('Corpus actual file/hash route or unique visit accounting differs')
        for key in count_fields:
            if any(type(v.get(key)) is not int or v[key] < 0 for v in visits) or totals.get(key) != sum(v[key] for v in visits):
                raise RuntimeError('Corpus per-path file/hash accounting differs from totals')
        for visit in visits:
            path = visit['path']
            if path.startswith('<'):
                if (path != '<unattributed-buffer>' or visit['file_opens'] or visit['returned_bytes']
                        or 'ByzantineStartupHash.FastHash::Create()' not in visit['entrypoint']):
                    raise RuntimeError('Corpus unattributed file reads refused')
                continue
            secure(stage, path)
            visited[outcome].add(path)
            if path not in assets[outcome]:
                raise RuntimeError('Corpus observed asset is unbound')
            if visit['hash_calls'] and (visit.get('algorithms') != ['ByzantineStartupHash.WindowsSha256']
                    or visit.get('digests') != [assets[outcome][path]['sha256'].upper()]
                    or visit['hashed_bytes'] != assets[outcome][path]['bytes'] * visit['hash_calls']):
                raise RuntimeError('Corpus actual file hash differs from bound bytes')
        signature = digest({'totals': totals, 'visits': visits})
        key = provider, outcome
        if key in trace and trace[key] != signature:
            raise RuntimeError('Corpus repeated file/hash accounting differs')
        trace[key] = signature
    # Asset identities are checked against the immutable indexed baseline and
    # plan bytes; check_assets already verified those files and the bundle.
    for outcome, names in visited.items():
        if set(assets[outcome]) != names:
            raise RuntimeError('Corpus asset inventory differs from actual visited union')
        for name, row in assets[outcome].items():
            if outcome == 'candidate' and name in by_target:
                operation = by_target[name]
                if operation['after'] is None:
                    raise RuntimeError('Candidate corpus visited an archived PNG')
                path, fingerprint = secure(stage / 'bundle', name), operation['after']
                size = path.stat().st_size
            else:
                if name not in art:
                    raise RuntimeError('Corpus asset is outside captured provider art')
                path, fingerprint, size = secure(baseline / 'art', name), art[name]['sha256'], art[name]['bytes']
            if row != {'sha256': fingerprint, 'bytes': size} or sha(path) != fingerprint:
                raise RuntimeError('Corpus asset bytes differ from captured/mapped exact candidate')


def check_mask_exception(stage, item, gate_settings=None):
    exception = item.get('codecException', {})
    if not exception.get('reason') or not isinstance(exception.get('settings'), dict) or not exception['settings']:
        raise RuntimeError('BC7 mask requires exact reviewed reason/settings')
    receipts = []
    for key, passed, fmt in (('failedControl', False, 'BC3_UNORM'),
                             ('successfulControl', True, 'BC7_UNORM')):
        row = exception.get(key, {})
        if not row.get('source') or not row.get('sha256'):
            raise RuntimeError('BC7 mask requires failed/success control receipt bindings')
        path = secure(stage, row['source'])
        if sha(path) != row['sha256']:
            raise RuntimeError('BC7 mask control receipt hash differs')
        receipt = read(path)
        if (receipt.get('schema') != 'troop_dds_mask_codec_control/1'
                or receipt.get('passed') is not passed or receipt.get('format') != fmt
                or receipt.get('source') != item['source']
                or receipt.get('sourceSHA256') != item['oldSHA256']
                or not receipt.get('gateSettings')
                or receipt.get('gateSettingsSHA256') != digest(receipt['gateSettings'])
                or (gate_settings is not None and receipt['gateSettings'] != gate_settings)):
            raise RuntimeError('BC7 mask control differs from exact source/format/gates')
        receipts.append(receipt)
    if (receipts[0]['gateSettings'] != receipts[1]['gateSettings']
            or receipts[1].get('settings') != exception['settings']
            or receipts[1].get('candidateSHA256') != item['newSHA256']):
        raise RuntimeError('BC7 exception must preserve quality gates and bind actual encoder/candidate')


def required_source_paths(repo, commit):
    files = subprocess.check_output(['git', '-C', str(repo), 'ls-tree', '-r', '--name-only',
                                     commit, '--', REL], text=True, encoding='utf-8').splitlines()
    required = {p for p in files if p.endswith(SUFFIXES) and
                not any(part in ('bin', 'obj', '__pycache__') for part in Path(p).parts)} | set(EXTRA)
    if not {REL + '/release/capture.py', REL + '/release/transaction.py', REL + '/release/build_plan.py'}.issubset(required):
        raise RuntimeError('Committed release sources incomplete')
    return required


def check_source(repo, stage, plan):
    frozen = stage / 'src'
    required = required_source_paths(repo, plan['sourceCommit'])
    if set(plan['sourceBindings']) != required:
        raise RuntimeError('Complete child/tool source inventory differs')
    dirty_tools = subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain', '--', *EXTRA],
                                         text=True, encoding='utf-8')
    if dirty_tools.strip():
        raise RuntimeError('Shared executing tools must be committed and clean')
    for relative in sorted(required):
        blob = subprocess.check_output(['git', '-C', str(repo), 'show', plan['sourceCommit'] + ':' + relative])
        exported = secure(frozen, relative).read_bytes()
        binding = {'blobSHA256': hashlib.sha256(blob).hexdigest(), 'exportSHA256': hashlib.sha256(exported).hexdigest()}
        if (blob.replace(b'\r\n', b'\n') != exported.replace(b'\r\n', b'\n')
                or b'\0' in blob or plan['sourceBindings'][relative] != binding):
            raise RuntimeError('Committed/export source differs: ' + relative)
        if relative in EXTRA and (repo / relative).read_bytes().replace(b'\r\n', b'\n') != exported.replace(b'\r\n', b'\n'):
            raise RuntimeError('Executing shared tool differs from reviewed export')
    if sha(__file__) != sha(frozen / REL / 'release/transaction.py'):
        raise RuntimeError('Execute the committed exported transaction guard')


def check_review(review, source_commit, plan_sha, operations_sha):
    text = review.read_text(encoding='utf-8')
    for label, expected in (('Result', '**PASS**'), ('Source commit', '`' + source_commit + '`'),
                            ('Plan SHA-256', '`' + plan_sha + '`'), ('Operations SHA-256', '`' + operations_sha + '`')):
        values = re.findall(r'^\s*' + re.escape(label) + r':\s*(.*?)\s*$', text, re.M | re.I)
        if len(values) != 1 or values[0].lower() != expected.lower():
            raise RuntimeError('Independent review must bind exact ' + label)


def check_owned(game, rows, after=False, mixed=False):
    for row in rows:
        current = file_hash(game, row['target'])
        permitted = (row['before'], row['after']) if mixed else (row['after'] if after else row['before'],)
        if current not in permitted:
            raise RuntimeError('Unexpected owned target bytes: ' + row['target'])


def check_rollback_state(game, baseline, protected, stack, rows):
    """Permit only this receipt's exact before/after bytes, including a resume."""
    check_owned(game, rows, mixed=True)
    expected = dict(protected)
    substitutes = {}
    for row in rows:
        current = file_hash(game, row['target'])
        if current is None:
            expected.pop(row['target'], None)
        else:
            expected[row['target']] = current
        if Path(row['target']).suffix == '.dll':
            substitutes[row['target']] = current
    check_stack(game, baseline, stack, substitutes)
    if inventory(game) != expected:
        raise RuntimeError('Rollback protected/full inventory differs')


def ensure_space(path, required_bytes, phase, reserve_bytes=RESERVE_BYTES):
    free = shutil.disk_usage(path).free
    if free < required_bytes + reserve_bytes:
        raise RuntimeError('Insufficient space for ' + phase + ': required=' + str(required_bytes)
                           + ', reserve=' + str(reserve_bytes) + ', free=' + str(free))
    return {'requiredBytes': required_bytes, 'reserveBytes': reserve_bytes, 'freeBytes': free}


def install_disk_projection(game, stage, rows):
    before = sum(secure(game, r['target']).stat().st_size for r in rows if r['before'] is not None)
    after = sum(secure(stage / 'bundle', r['source']).stat().st_size for r in rows if r['after'] is not None)
    # Original backups remain; additions/staging occupy at most the complete
    # after set. Rollback preserves replacements and stages one original at a
    # time, so allow their retained after set plus the largest original.
    replaced = [r for r in rows if r['kind'] == 'replace']
    rollback = sum(secure(stage / 'bundle', r['source']).stat().st_size for r in replaced)
    rollback += max((secure(game, r['target']).stat().st_size for r in replaced), default=0)
    result = ensure_space(game, before + after + rollback, 'backup, install and retained rollback')
    result.update(beforeBytes=before, afterBytes=after, rollbackScratchBytes=rollback)
    return result


def prepare_backup(game, backup, rows, guard):
    guard.game_closed()
    guard.no_other_installer()
    backup.mkdir(parents=True, exist_ok=False)
    for row in rows:
        if row['before'] is None:
            continue
        guard.game_closed()
        guard.no_other_installer()
        target = secure(game, row['target'])
        if file_hash(game, row['target']) != row['before']:
            raise RuntimeError('Backup source changed before copy')
        ensure_space(game, target.stat().st_size, 'original backup copy')
        dest = secure(backup / 'before', row['target'])
        dest.parent.mkdir(parents=True, exist_ok=True)
        with target.open('rb') as src, dest.open('xb') as out:
            shutil.copyfileobj(src, out, length=1024 * 1024)
        if sha(dest) != row['before'] or sha(target) != row['before']:
            raise RuntimeError('Exact backup failed/source changed')


def install_files(game, stage, backup, rows, guard, boundary=None):
    # Candidate copies are staged outside scanning, so failed/partial copies do
    # not create unknown bytes in a live plugin directory.
    for row in rows:
        guard.game_closed()
        guard.no_other_installer()
        if file_hash(game, row['target']) != row['before']:
            raise RuntimeError('Target changed immediately before operation')
        target = secure(game, row['target'])
        if row['kind'] == 'archive':
            dest = secure(backup / 'withdrawn', row['target'])
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists():
                raise RuntimeError('Unexpected withdrawn destination')
            guard.game_closed()
            guard.no_other_installer()
            if file_hash(game, row['target']) != row['before']:
                raise RuntimeError('PNG changed before archive move')
            os.rename(target, dest)
            if sha(dest) != row['before']:
                raise RuntimeError('Withdrawn PNG hash differs')
        else:
            source = secure(stage / 'bundle', row['source'])
            ensure_space(game, source.stat().st_size, 'independent candidate copy')
            temp = secure(backup / 'staged', row['target'])
            temp.parent.mkdir(parents=True, exist_ok=True)
            with source.open('rb') as src, temp.open('xb') as out:
                shutil.copyfileobj(src, out, length=1024 * 1024)
            if sha(temp) != row['after'] or sha(source) != row['after']:
                raise RuntimeError('Candidate changed during staging')
            guard.game_closed()
            guard.no_other_installer()
            if file_hash(game, row['target']) != row['before']:
                raise RuntimeError('Target changed before atomic replacement')
            target.parent.mkdir(parents=True, exist_ok=True)
            if row['kind'] == 'add':
                # Windows rename refuses existing destinations. Promotion is
                # Windows-only; never use replace for a supposedly absent add.
                if os.name != 'nt':
                    raise RuntimeError('DDS addition needs Windows exclusive rename semantics')
                os.rename(temp, target)
            else:
                os.replace(temp, target)
            if sha(target) != row['after']:
                raise RuntimeError('Installed candidate hash differs')
        if boundary:
            boundary(row)


def restore_files(game, backup, rows, guard, boundary=None):
    guard.game_closed()
    guard.no_other_installer()
    check_owned(game, rows, mixed=True)
    # Verify the whole original set before restoring any one file.
    for row in rows:
        if row['before'] is not None and file_hash(backup / 'before', row['target']) != row['before']:
            raise RuntimeError('Rollback backup differs')
        if row['kind'] == 'archive' and file_hash(game, row['target']) is None:
            if file_hash(backup / 'withdrawn', row['target']) != row['before']:
                raise RuntimeError('Withdrawn PNG differs; no unexplained recreation')
    attempt = backup / ('recovery-' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S-%f'))
    attempt.mkdir(exist_ok=False)
    restored = []
    for row in reversed(rows):
        target = secure(game, row['target'])
        current = file_hash(game, row['target'])
        if current == row['before']:
            continue
        if current != row['after']:
            raise RuntimeError('Target changed during restoration')
        guard.game_closed()
        guard.no_other_installer()
        if row['kind'] == 'archive':
            original = secure(backup / 'withdrawn', row['target'])
            guard.game_closed()
            guard.no_other_installer()
            if file_hash(game, row['target']) is not None or sha(original) != row['before']:
                raise RuntimeError('Archive/current target changed during restoration')
            if os.name != 'nt':
                raise RuntimeError('Restoration needs Windows exclusive rename semantics')
            os.rename(original, target)
            if sha(target) != row['before']:
                raise RuntimeError('Restored original PNG hash differs')
            restored.append(row['target'])
            if boundary:
                boundary(row)
            continue
        temp = None
        if row['before'] is not None:
            temp = secure(attempt / 'staged', row['target'])
            temp.parent.mkdir(parents=True, exist_ok=True)
            ensure_space(game, secure(backup / 'before', row['target']).stat().st_size,
                         'original restoration staging')
            with secure(backup / 'before', row['target']).open('rb') as src, temp.open('xb') as out:
                shutil.copyfileobj(src, out, length=1024 * 1024)
            if sha(temp) != row['before']:
                raise RuntimeError('Restoration staging hash differs')
        if current is not None:
            kept = secure(attempt / 'failed-candidates', row['target'])
            kept.parent.mkdir(parents=True, exist_ok=True)
            if kept.exists():
                raise RuntimeError('Unexpected failed candidate destination')
            if row['kind'] == 'add':
                guard.game_closed()
                guard.no_other_installer()
                if file_hash(game, row['target']) != row['after']:
                    raise RuntimeError('Addition changed before rollback move; no overwrite')
                os.rename(target, kept)
            else:
                # Preserve a replacement before atomically restoring the prior
                # bytes; a failed backup/staging copy never removes the live DLL.
                ensure_space(game, target.stat().st_size, 'retained failed replacement')
                with target.open('rb') as src, kept.open('xb') as out:
                    shutil.copyfileobj(src, out, length=1024 * 1024)
            if sha(kept) != row['after']:
                raise RuntimeError('Retained candidate hash differs')
        if row['before'] is not None:
            guard.game_closed()
            guard.no_other_installer()
            if file_hash(game, row['target']) != row['after']:
                raise RuntimeError('Replacement changed before restoration; no overwrite')
            os.replace(temp, target)
            if sha(target) != row['before']:
                raise RuntimeError('Restored target hash differs')
        restored.append(row['target'])
        if boundary:
            boundary(row)
    check_owned(game, rows)
    return restored


def run(command, log):
    p = subprocess.run(list(map(str, command)), capture_output=True, text=True, encoding='utf-8', errors='replace')
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(p.stdout + p.stderr, encoding='utf-8')
    if p.returncode:
        raise RuntimeError('Gate failed: ' + log.name + '\n' + p.stdout[-1600:] + p.stderr[-1600:])
    return p


def candidate_environment(stage, rows):
    """Reuse only an exact, verified DLL environment; never refresh it silently."""
    env = secure(stage, 'candidate-env')
    expected = {}
    for row in rows:
        if Path(row['target']).suffix == '.dll':
            name = Path(row['target']).name
            if name.casefold() in {n.casefold() for n in expected}:
                raise RuntimeError('Candidate assembly filename collision')
            expected[name] = row
    if not env.exists():
        ensure_space(stage, sum(secure(stage / 'bundle', r['source']).stat().st_size
                               for r in expected.values()), 'candidate ABI environment')
        env.mkdir(exist_ok=False)
        for name, row in expected.items():
            source = secure(stage / 'bundle', row['source'])
            dest = secure(env, name)
            with source.open('rb') as src, dest.open('xb') as out:
                shutil.copyfileobj(src, out, length=1024 * 1024)
            if sha(dest) != row['after'] or sha(source) != row['after']:
                raise RuntimeError('Candidate ABI environment copy changed')
    actual = set()
    for p in env.rglob('*'):
        relative = p.relative_to(env).as_posix()
        secure(env, relative)
        if p.is_file():
            actual.add(relative)
    if actual != set(expected):
        raise RuntimeError('Candidate ABI environment has undeclared/missing files')
    for name, row in expected.items():
        if file_hash(env, name) != row['after']:
            raise RuntimeError('Existing candidate ABI environment differs; no refresh')
    return env


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=('verify', 'install', 'rollback'))
    ap.add_argument('--repo', required=True)
    ap.add_argument('--game', required=True)
    ap.add_argument('--plan', required=True)
    ap.add_argument('--baseline', required=True)
    ap.add_argument('--review', required=True)
    ap.add_argument('--receipt')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    repo, game, baseline = map(canonical_absolute, (a.repo, a.game, a.baseline))
    planfile, review = map(canonical_absolute, (a.plan, a.review))
    stage, plan = planfile.parent, read(planfile)
    if stage.is_relative_to(game) or baseline.is_relative_to(game) or os.name != 'nt':
        raise RuntimeError('Windows promotion with staging/baseline outside game is required')
    protected, stack = check_assets(stage, plan, baseline)
    if canonical_absolute(read(baseline / 'index.json')['game']) != game:
        raise RuntimeError('Transaction game differs from captured canonical installation')
    plan_sha, review_sha = sha(planfile), sha(review)
    check_review(review, plan['sourceCommit'], plan_sha, plan['operationsSHA256'])
    check_source(repo, stage, plan)
    sys.path.insert(0, str(repo / 'tools/abi'))
    sys.path.insert(0, str(repo / 'tools/game_install'))
    import install_abi_migration as guard
    import install_lock as lock
    guard.game_closed()
    guard.no_other_installer()
    rows = plan['operations']
    owned = {r['target'] for r in rows}
    after_inventory = {k: v for k, v in protected.items() if k not in owned}
    after_inventory.update({r['target']: r['after'] for r in rows if r['after'] is not None})
    substitutes = {r['target']: r['after'] for r in rows if Path(r['target']).suffix == '.dll'}
    backup, backup_started, began = None, False, False
    attempt = None
    token = lock.acquire(str(game), 'Sol troop DDS 20261012', 'Exact reviewed DDS/metadata/loaders/PNG archives; preserve unrelated files')
    if not token:
        raise RuntimeError('Shared install lock held; no writes')
    try:
        attempt = secure(stage, 'gates/' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S-%f'))
        attempt.mkdir(parents=True, exist_ok=False)
        guard.game_closed()
        guard.no_other_installer()
        check_source(repo, stage, plan)
        currency_path = attempt / 'currency-promote.json'
        run(['pwsh', '-NoProfile', '-File', stage / 'src' / EXTRA[-1], '-GamePath', game,
             '-OutputPath', currency_path], attempt / 'currency-promote.log')
        currency = read(currency_path)
        if currency.get('current') is not True or currency.get('passed') is not True or currency['installedSha256'].lower() != stack['BepInEx/plugins/000shcdese/SHCDESE.dll']:
            raise RuntimeError('Fresh official SE gate/current build hash failed')
        abi_project = stage / 'src/tools/abi/AbiCheck/AbiCheck.csproj'
        ensure_space(stage, 0, 'ABI build scratch reserve')
        run(['dotnet', 'build', abi_project, '-c', 'Release', '-nologo', '-v', 'q'], attempt / 'abi-build.log')
        abi_dll = abi_project.parent / 'bin/Release/net9.0/AbiCheck.dll'

        def abi(name, candidate=False):
            guard.game_closed()
            guard.no_other_installer()
            command = ['dotnet', abi_dll, '--game', game, '--native', '--quiet', '--json', attempt / (name + '.json')]
            if candidate:
                command += ['--env', candidate_environment(stage, rows)]
            p = run(command, attempt / (name + '.log'))
            line = next((s for s in p.stdout.splitlines() if s.startswith('PASS:')), None)
            if line is None:
                raise RuntimeError('Missing whole-install native ABI PASS')
            return line

        if a.mode == 'rollback':
            if not a.receipt:
                raise RuntimeError('Rollback requires exact installation receipt')
            receipt = read(canonical_absolute(a.receipt))
            if (receipt['schema'] != 'troop_dds_install_receipt/1' or receipt['planSHA256'] != plan_sha
                    or receipt['operations'] != rows or canonical_absolute(receipt['game']) != game
                    or receipt.get('sourceCommit') != plan['sourceCommit']
                    or receipt.get('baselineIndexSHA256') != plan['baselineIndexSHA256']
                    or receipt.get('reviewSHA256') != review_sha
                    or receipt.get('state') not in ('BACKED_UP', 'INSTALLED')):
                raise RuntimeError('Unexpected rollback receipt')
            if not re.fullmatch(r'BepInEx/plugins_archive/troop-dds-\d{8}-\d{6}-\d{6}', receipt['backup']):
                raise RuntimeError('Rollback backup is outside this transaction namespace')
            backup = secure(game, receipt['backup'])
            if not backup.is_relative_to(game / 'BepInEx/plugins_archive'):
                raise RuntimeError('Rollback backup outside archive')
            check_rollback_state(game, baseline, protected, stack, rows)
            for r in rows:
                if r['before'] is not None and file_hash(backup / 'before', r['target']) != r['before']:
                    raise RuntimeError('Rollback original backup differs')
                if (r['kind'] == 'archive' and file_hash(game, r['target']) is None
                        and file_hash(backup / 'withdrawn', r['target']) != r['before']):
                    raise RuntimeError('Rollback withdrawn original differs')
            if a.dry_run:
                print('ROLLBACK DRY RUN PASS: exact owned set, backups and complete protected stack')
                return
            began = True
            restored = restore_files(game, backup, rows, guard)
            final_abi = abi('rollback-abi-after')
            check_stack(game, baseline, stack)
            if inventory(game) != protected:
                raise RuntimeError('Rollback full protected inventory differs')
            note = {'schema': 'troop_dds_rollback_receipt/1', 'planSHA256': plan_sha,
                    'restored': restored, 'abi': final_abi, 'gateDirectory': str(attempt), 'gameStartedOrControlled': False}
            write(attempt / 'rollback-receipt.json', note)
            lock.journal(str(game), {'session': 'Sol troop DDS 20261012', 'action': 'rollback',
                'summary': 'Exact DDS additions archived; previous PNG/manifests/loaders restored', 'receipt': str(attempt / 'rollback-receipt.json'), 'abicheck': final_abi})
            print('ROLLBACK PASS:', final_abi)
            return
        if inventory(game) != protected:
            raise RuntimeError('Full plugin/config baseline churn; replan, do not refresh implicitly')
        check_stack(game, baseline, stack)
        check_owned(game, rows)
        before_abi, candidate_abi = abi('abi-before'), abi('abi-candidate', candidate=True)
        if sha(planfile) != plan_sha or sha(review) != review_sha:
            raise RuntimeError('Plan/review changed')
        check_assets(stage, plan, baseline)
        check_source(repo, stage, plan)
        check_stack(game, baseline, stack)
        if inventory(game) != protected:
            raise RuntimeError('Full baseline changed during gated planning')
        if a.mode == 'verify' or a.dry_run:
            print('DRY RUN PASS: exact DDS adds/PNG archives/metadata/loaders;', candidate_abi)
            return
        if not a.receipt:
            raise RuntimeError('Install requires fresh receipt path')
        receipt_path = canonical_absolute(a.receipt)
        if receipt_path.exists() or receipt_path.is_relative_to(game):
            raise RuntimeError('Use fresh receipt outside game')
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
        backup = secure(game, 'BepInEx/plugins_archive/troop-dds-' + stamp)
        guard.game_closed()
        guard.no_other_installer()
        disk = install_disk_projection(game, stage, rows)
        backup_started = True
        prepare_backup(game, backup, rows, guard)
        check_owned(game, rows)
        if inventory(game) != protected:
            raise RuntimeError('Baseline changed while preparing backup')
        intent = {'schema': 'troop_dds_install_receipt/1', 'state': 'BACKED_UP',
                  'sourceCommit': plan['sourceCommit'], 'planSHA256': plan_sha, 'reviewSHA256': review_sha,
                  'baselineIndexSHA256': plan['baselineIndexSHA256'], 'game': str(game),
                  'backup': backup.relative_to(game).as_posix(), 'operations': rows,
                  'beforeABI': before_abi, 'candidateABI': candidate_abi,
                  'gameStartedOrControlled': False, 'liveAcceptance': 'pending author startup/artwork/gameplay verdict'}
        write(receipt_path, intent)
        write(backup / 'receipt.json', intent)
        intent_sha = sha(receipt_path)
        began = True
        lock.journal(str(game), {'session': 'Sol troop DDS 20261012', 'action': 'write-begin',
            'sourceCommit': plan['sourceCommit'], 'planSHA256': plan_sha, 'ownedOperations': len(rows)})
        install_files(game, stage, backup, rows, guard)
        check_owned(game, rows, after=True)
        final_abi = abi('abi-after')
        check_stack(game, baseline, stack, substitutes)
        check_source(repo, stage, plan)
        if sha(planfile) != plan_sha or sha(review) != review_sha:
            raise RuntimeError('Exact reviewed plan changed during live writes')
        if inventory(game) != after_inventory:
            raise RuntimeError('Unrelated plugin/config changed; no broad recovery')
        for r in rows:
            if r['before'] is not None and file_hash(backup / 'before', r['target']) != r['before']:
                raise RuntimeError('Final rollback backup changed')
        if sha(receipt_path) != intent_sha or sha(backup / 'receipt.json') != intent_sha:
            raise RuntimeError('Owned rollback intent receipt changed; no overwrite')
        receipt = {'schema': 'troop_dds_install_receipt/1', 'state': 'INSTALLED',
                   'installedAtUTC': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   'sourceCommit': plan['sourceCommit'], 'planSHA256': plan_sha, 'reviewSHA256': review_sha,
                   'baselineIndexSHA256': plan['baselineIndexSHA256'], 'game': str(game),
                   'backup': backup.relative_to(game).as_posix(), 'operations': rows,
                   'protectedFiles': len(protected) - sum(r['before'] is not None for r in rows),
                   'executableFiles': len(stack), 'dependencyCurrency': currency,
                   'diskBudget': disk, 'gateDirectory': str(attempt),
                   'beforeABI': before_abi, 'candidateABI': candidate_abi, 'afterABI': final_abi,
                   'gameStartedOrControlled': False, 'liveAcceptance': 'pending author startup/artwork/gameplay verdict'}
        write(receipt_path, receipt)
        write(backup / 'receipt.json', receipt)
        lock.journal(str(game), {'session': 'Sol troop DDS 20261012', 'action': 'verified',
            'summary': 'Exact DDS/metadata/loaders installed; PNG sources archived; whole native ABI and preserved complete stack PASS',
            'receipt': str(receipt_path), 'abicheck': final_abi})
        print('INSTALLED;', final_abi)
    except BaseException as error:
        if began or backup_started:
            note = {'schema': 'troop_dds_install_failure/1', 'error': str(error),
                    'sourceCommit': plan['sourceCommit'], 'planSHA256': plan_sha,
                    'backup': backup.relative_to(game).as_posix(), 'operations': rows,
                    'mode': a.mode, 'liveWriteStarted': began, 'gateDirectory': str(attempt)}
            try:
                if began and a.mode != 'rollback':
                    note['restored'] = restore_files(game, backup, rows, guard)
                else:
                    # Backup-only failures must leave the original active set.
                    # A failed explicit rollback is measured and reported as-is;
                    # no unknown target or foreign change is overwritten.
                    check_owned(game, rows, mixed=(a.mode == 'rollback'))
            except BaseException as recovery_error:
                note['recoveryError'] = str(recovery_error)
            # Run the whole native checker after every attempted live write,
            # even when narrow recovery itself refused an unexpected state.
            try:
                note['abi'] = abi('abi-restored')
                check_owned(game, rows)
                check_stack(game, baseline, stack)
                if inventory(game) != protected:
                    raise RuntimeError('Protected full inventory differs after restoration')
                note['state'] = 'FAILED; exact baseline verified restored'
            except BaseException as verification_error:
                note['recoveryError'] = (note.get('recoveryError', '') + '\n' + str(verification_error)).strip()
            if note.get('recoveryError'):
                note['state'] = 'FAILED; recovery incomplete'
            write(attempt / 'promotion-failure.json', note)
            lock.journal(str(game), {'session': 'Sol troop DDS 20261012', 'action': 'failure',
                'summary': note['state'], 'receipt': str(attempt / 'promotion-failure.json'), 'abicheck': note.get('abi')})
            if note.get('recoveryError'):
                raise RuntimeError(str(error) + '\nRecovery: ' + note['recoveryError']) from error
        raise
    finally:
        if not lock.release(str(game), token):
            raise RuntimeError('Owned transaction lock release failed')


if __name__ == '__main__':
    main()
