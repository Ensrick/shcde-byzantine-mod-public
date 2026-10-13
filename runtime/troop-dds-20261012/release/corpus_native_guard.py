"""Separate generic-corpus provenance contract; no encode, install or game API.

Consumes actual producer schemas through exact portable copies. Pixel metrics
remain actual producer evidence and the independent complete-corpus gates.
"""
import contextlib
import hashlib
import json
import math
import re
import struct
import sys
import sysconfig
from pathlib import Path

if 't' not in globals():
    import transaction as t

KIND = 'corpus-native-bc7-repair'
SCHEMA = 'troop_dds_corpus_native_page_proof/1'
SOURCES = {'corpus_producer.py', 'corpus_engine.py', 'corpus_repair.py', 'block_codec.py',
           'block_select.py', 'quality.py', 'pipeline.py'}
CODEC_ORIGINAL = 'e78316766594da52ed9b393b234e15fdb96494936541b1cb107801930fa6850f'
EXTERNAL = 'D:/CodexWork/shcde-byzantine-mod/bc7-dds-20261012'
CONFIGS = [[4, r, s] for r in range(4) for s in (0, 1)] + [[5, r, 0] for r in range(4)]
BUDGETS = [{'configurations': [[4, 0, 0], [4, 0, 1], [5, 0, 0]], 'starts': 1, 'iterations': 1},
           {'configurations': [[4, 0, 0], [4, 0, 1], [5, 0, 0]], 'starts': 6, 'iterations': 8},
           {'configurations': CONFIGS, 'starts': 12, 'iterations': 8}]


def require(condition, message):
    if not condition:
        raise RuntimeError('Generic corpus: ' + message)


def lines(path, maximum=64 * 1024 * 1024):
    require(path.stat().st_size <= maximum, 'JSONL size bound exceeded')
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'duplicate JSONL key')
            result[key] = value
        return result
    with path.open(encoding='utf-8-sig') as stream:
        for line in stream:
            require(0 < len(line) <= 2 * 1024 * 1024, 'missing/oversized JSONL row')
            yield json.loads(line, object_pairs_hook=unique, parse_constant=lambda _: (_ for _ in ()).throw(RuntimeError('Nonfinite JSON')))


def stamp(path):
    value = path.stat()
    return t.sha(path), value.st_size, value.st_mtime_ns


class Evidence:
    def __init__(self, paths, inputs, package):
        self.paths, self.inputs, self.package = paths, inputs, package
        self.generic = package['generic']
        self.before = {name: stamp(path) for name, path in paths.items()}
        self.batch_cache = None

    def named(self, name, fingerprint=None, raw=False):
        require(name in self.paths, 'missing portable role ' + str(name))
        row = self.inputs[name]
        if fingerprint is not None:
            require(row.get('ddsSHA256', row['sha256']) == fingerprint if raw else row['sha256'] == fingerprint,
                    'portable input hash differs: ' + name)
        return self.paths[name]

    def role(self, name):
        return self.named(self.generic[name])

    def read(self, name):
        return t.codec_read(self.role(name))

    def output(self, relative, fingerprint=None, raw=False, job=False):
        t.codec_relative(relative)
        key = self.generic['jobPrefix'] + '/' + relative if job else relative
        t.codec_relative(key)
        names = self.generic['outputs']
        require(key in names, 'unbound producer output ' + key)
        name = names[key]
        return name, self.named(name, fingerprint, raw)

    def original(self, relative, fingerprint):
        t.codec_relative(relative)
        name = self.generic['contexts'].get(relative)
        row = self.inputs.get(name, {})
        require(row.get('basis') == 'baseline-art' and row.get('source') == relative and row.get('sha256') == fingerprint,
                'captured original context differs')
        return self.named(name)

    def close(self):
        require(self.before == {name: stamp(path) for name, path in self.paths.items()}, 'portable inputs changed before/end')


def alias_rows(proof, item, initial, final, census):
    source_sha = item['oldSHA256']
    require(census['schema'] == 'troop_dds_repair_generalization_metadata_census/1' and census['diagnosticOnly'] is True
            and census['candidateModified'] is False and census['additionalPixelDecoding'] is False
            and census['sourceAndMetadataIdentitiesUnchanged'] is True, 'original census provenance boundary differs')
    original = sorted([r for r in initial['files'] if r['oldSHA256'] == source_sha], key=lambda r: r['target'])
    published = sorted([r for r in final['files'] if r['oldSHA256'] == source_sha], key=lambda r: r['target'])
    require(original and len(original) == len(published), 'original/final alias coverage differs')
    contexts = {a['source']: a for c in census['cohorts'] for a in c['aliases']}
    expected = []
    for before, after in zip(original, published):
        for key in ('source', 'target', 'oldSHA256', 'role', 'logicalWidth', 'logicalHeight', 'width', 'height'):
            require(before[key] == after[key], 'alias original identity/layout/role changed')
        require(before['source'] in contexts and contexts[before['source']]['oldSHA256'] == source_sha,
                'original alias context missing')
        require(after['newSHA256'] == item['newSHA256'] and after['format'] == 'BC7_UNORM', 'alias output identity diverged')
        context = contexts[before['source']]
        require(context['target'] == before['target'] and context['currentDDS_SHA256'] == before['newSHA256'], 'initial context differs')
        require(context['logicalDimensions'] == [before['logicalWidth'], before['logicalHeight']]
                and context['physicalDimensions'] == [before['width'], before['height']], 'context dimensions differ')
        expected.append({'role': before['role'], 'context': context})
    roles = {r['role'] for r in original}
    require(roles <= {'colour', 'mask', 'white-companion'} and not ('mask' in roles and len(roles) != 1), 'mixed/unknown semantic role')
    require(proof['role'] == ('mask' if 'mask' in roles else 'colour') and proof['aliases'] == expected,
            'page proof omitted/reordered/relabeled original aliases')
    require(item['source'] in {r['source'] for r in original}, 'mapped row is outside cohort')
    return original


def context_frames(context, item, evidence):
    frame = context['frameContext']
    path = evidence.original(frame['table'], frame['tableSHA256'])
    require(frame['kind'] in ('atlas', 'standing'), 'unknown original frame context')
    entries, seen = [], set()
    with path.open(encoding='utf-8-sig') as stream:
        if frame['kind'] == 'atlas':
            require(stream.readline().rstrip('\r\n') == 'slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu', 'original table header differs')
            for line in stream:
                parts = line.rstrip('\r\n').split('\t'); require(len(parts) == 10, 'original atlas columns differ')
                slot, alternate, page, x, y, w, h = map(int, parts[:7])
                pivot = list(map(float, parts[7:])); key = slot, alternate
                require(key not in seen and alternate in (0, 1) and min(slot, alternate, page, x, y) >= 0 and min(w, h) > 0
                        and x + w <= 4096 and y + h <= 4096 and all(map(math.isfinite, pivot)) and pivot[-1] > 0,
                        'original atlas identities/geometry differ')
                seen.add(key)
                if page == frame['page']:
                    entries.append({'slot': slot, 'alternate': alternate, 'page': page, 'x': x, 'y': y, 'width': w, 'height': h})
        else:
            for line in stream:
                if not line.strip() or line.startswith('#'):
                    continue
                parts = line.rstrip('\r\n').split('\t'); require(len(parts) == 8, 'original standing columns differ')
                if parts[0] != frame['bank']:
                    continue
                facing, x, y, w, h = map(int, parts[1:6])
                require(facing not in seen and 0 <= facing < 8 and all(math.isfinite(float(v)) for v in parts[6:]), 'standing facing/pivot differs')
                seen.add(facing); entries.append({'facing': facing, 'x': x, 'y': y, 'width': w, 'height': h})
            require(seen == set(range(8)), 'standing facing coverage omitted')
    require(len(entries) == frame['rowCount'] > 0, 'original frame count differs')
    for row in entries:
        require(min(row['x'], row['y']) >= 0 and min(row['width'], row['height']) > 0
                and row['x'] + row['width'] <= item['logicalWidth'] and row['y'] + row['height'] <= item['logicalHeight'],
                'selected frame exceeds original source page')
    return entries


def check_frames(proof, item, evidence):
    name, path = evidence.output(proof['frameReport']['source'], proof['frameReport']['sha256'], job=True)
    actual = iter(lines(path)); count = 0
    for number, alias in enumerate(proof['aliases']):
        context = alias['context']
        evidence.original(context['source'], context['oldSHA256'])
        if proof['role'] == 'mask':
            evidence.original(context['pairedOriginalColour'], context['pairedOriginalColourSHA256'])
        for entry in context_frames(context, item, evidence):
            row = next(actual, None)
            require(row is not None and row.get('alias') == context['source'] and row.get('contextNumber') == number
                    and row.get('frame') == entry and row.get('passed') is True and row.get('failures') == []
                    and row.get('supplementalFailures') == [], 'actual frame subset/order/identity/gates differ')
            if proof['role'] == 'mask':
                for channel in ('blue', 'alpha'):
                    measured = row['maskVisibleWeighted'][channel]
                    require(0 <= measured['mae'] <= 3 and 0 <= measured['p99'] <= 24, 'mask supplemental threshold failed')
            count += 1
    require(next(actual, None) is None and proof['gates']['frameCount'] == count, 'actual frame extra/count differs')
    gate = proof['gates']
    require(gate['passed'] is True and gate['failures'] == [] and gate['failedFrameCount'] == 0 and gate['physicalHardHoles'] == 0, 'final page gate failed')
    if proof['role'] == 'mask':
        require(gate['maskRawAlphaPassed'] is True and set(gate['rawAlpha']) == {'allPixels', 'nonzeroSourcePixels'}, 'raw mask alpha omitted')
        for metrics in gate['rawAlpha'].values():
            require(0 <= metrics['mae'] <= 2 and 0 <= metrics['p99'] <= 24 and 0 <= metrics['max'] <= 64, 'raw mask alpha failed')
    return count


def check_build(evidence, proof, recipe):
    binding = proof['fitter']; require(binding == recipe['fitter'], 'fitter recipe differs')
    require(binding['kind'] == 'reviewed_managed_fast_fitter' and binding['runtimeVersion'] == '9.0.13', 'unknown fitter/runtime')
    path = evidence.named(evidence.generic['buildReceipt'], binding['buildReceiptSHA256'])
    build = t.codec_read(path)
    require(build['schema'] == 'troop_dds_fast_bc7_build/1' and build['passed'] is True
            and build['sourceBefore'] == build['sourceAfter'] and build['toolchainBefore'] == build['toolchainAfter']
            and build['sourceAndCompilerRuntimeStable'] is True and build['nugetDependencies'] == [], 'actual build closure failed')
    require(build['binary'] == binding['worker'] and build['binarySHA256'] == binding['binarySHA256'], 'worker build identity differs')
    correspondence = evidence.generic['fitterInputs']; expected = {binding['buildReceipt']: {'sha256': binding['buildReceiptSHA256'], 'bytes': path.stat().st_size}}
    for category in ('sourceBefore', 'toolchainBefore', 'artifacts', 'capturedExplicitCompileProject'):
        require(build[category], 'build inventory missing')
        require(not set(expected) & set(build[category]), 'duplicate build inventory path')
        expected.update(build[category])
    require(set(correspondence) == set(expected) and binding['dotnet'] in expected and binding['worker'] in expected, 'fitter input correspondence incomplete')
    for original, row in expected.items():
        name = correspondence[original]
        require(evidence.inputs[name]['bytes'] == row['bytes'], 'fitter input length differs')
        evidence.named(name, row['sha256'])
    filenames = {'Codec.cs', 'Program.cs', 'FastBc7Fitter.csproj', 'global.json', 'build.py', 'controls.py', 'INTERFACE.md', 'README.md'}
    source_paths = {original.replace('\\', '/'): row for original, row in build['sourceBefore'].items()}
    require({Path(original).name for original in source_paths} == filenames
            and all(original.rsplit('/', 1)[0] == build['source'].replace('\\', '/') for original in source_paths),
            'actual fitter eight-file source set differs')
    for original in build['sourceBefore']:
        row = evidence.inputs[correspondence[original]]
        require(row['basis'] == 'source-export' and row['source'] == t.REL + '/conversion/fast_bc7_fitter/' + Path(original).name,
                'compiled fitter source is outside exact release export')
    require(build['compileSourceFiles'] == ['Codec.cs', 'Program.cs'] and build['implicitSourceGlobsEnabled'] is False,
            'actual fitter compile membership differs')
    wrapper = build['executedWrapperSource']; wrapper_source = build['source'].rstrip('/\\') + '/build.py'
    source_row = source_paths[wrapper_source.replace('\\', '/')]
    require(wrapper['path'].replace('\\', '/') == wrapper_source.replace('\\', '/')
            and wrapper['rawBootstrapSHA256'] == wrapper['executedCapturedSHA256'] == source_row['sha256'],
            'actual fitter executed wrapper differs')
    import xml.etree.ElementTree as ET
    project_original = next(p for p in build['sourceBefore'] if Path(p).name == 'FastBc7Fitter.csproj')
    project = ET.fromstring(evidence.named(correspondence[project_original]).read_bytes())
    group = ET.SubElement(project, 'ItemGroup')
    for name in ('Codec.cs', 'Program.cs'):
        ET.SubElement(group, 'Compile', Include=str(Path(build['source']) / name))
    expected_project = ET.tostring(project, encoding='utf-8', xml_declaration=True)
    generated = build['capturedExplicitCompileProject']; require(len(generated) == 1, 'captured explicit project missing/extra')
    generated_path = next(iter(generated))
    require(evidence.named(correspondence[generated_path]).read_bytes() == expected_project, 'actual captured compile project altered')
    command = build['command']
    require(command[0] == binding['dotnet'] and command[1:3] == ['build', generated_path]
            and all(value in command for value in ('-p:ImportDirectoryBuildProps=false', '-p:ImportDirectoryBuildTargets=false',
                '-p:EnableDefaultItems=false', '-p:UseSharedCompilation=false', '-nodeReuse:false', '--disable-build-servers')),
            'actual build command enables uncontrolled imports/items/server')
    return binding


def check_batch(evidence, option, payload, binding):
    trace = option['fitInputTrace']; require(trace['pathBase'] == 'corpus_output', 'unknown fit path base')
    resolved = {}
    for kind in ('input', 'output', 'receipt'):
        resolved[kind] = evidence.output(trace[kind]['source'], trace[kind]['sha256'])[1]
    cache_key = tuple(stamp(resolved[k]) for k in ('input', 'output', 'receipt'))
    if evidence.batch_cache is None or evidence.batch_cache[0] != cache_key:
        evidence.batch_cache = (cache_key, list(lines(resolved['input'])), list(lines(resolved['output'])), t.codec_read(resolved['receipt']))
    _, request_rows, result_rows, receipt = evidence.batch_cache
    header, requests = request_rows[0], request_rows[1:]
    require(header['schema'] == 'troop_dds_fast_bc7_fit_batch/1' and header['pixelOrder'] == 'native-bottom-up-x+4*y'
            and header['records'] == len(requests) and 1 <= len(requests) <= 256, 'bounded batch input differs')
    budget = {k: header[k] for k in ('configurations', 'starts', 'iterations')}
    require(budget in BUDGETS and budget == option['budget'], 'unreviewed/mixed fit budget')
    require(receipt['schema'] == 'troop_dds_corpus_fit_batch_receipt/1' and receipt['inputSHA256'] == t.sha(resolved['input'])
            and receipt['outputSHA256'] == t.sha(resolved['output']) and receipt['binding'] == binding
            and receipt['completePageProof'] is False, 'actual fit batch receipt differs')
    command = receipt['command']
    require(command[:8] == [binding['dotnet'], 'exec', '--fx-version', '9.0.13', '--roll-forward', 'Disable', binding['worker'], 'fit']
            and len(command) == 12 and command[8] == '--input' and command[10] == '--output', 'fitter argv/runtime policy differs')
    relative_root = evidence.generic['outputRelativeRoot']; t.codec_relative(relative_root)
    require(relative_root.startswith('conversion/corpus-repairs/') and len(relative_root.split('/')) >= 3,
            'actual producer output is outside reviewed corpus namespace')
    output_root = evidence.read('recipe')['outputRoot'].replace('\\', '/').rstrip('/') + '/' + relative_root
    require(command[9].replace('\\', '/') == output_root + '/' + trace['input']['source']
            and command[11].replace('\\', '/') == output_root + '/' + trace['output']['source'],
            'actual fit command input/output is unrelated to retained trace')
    first, footer = result_rows[0], result_rows[-1]
    require(len(result_rows) == len(requests) + 2 and first['schema'] == 'troop_dds_fast_bc7_fit_results/1'
            and first['inputSHA256'] == receipt['inputSHA256'] and first['binarySHA256'] == binding['binarySHA256']
            and first['runtimeVersion'] == '9.0.13' and first['jitPolicy'] == '0'
            and first['pixelOrder'] == header['pixelOrder'] and first['records'] == len(requests)
            and all(first[k] == budget[k] for k in budget)
            and footer['schema'] == 'troop_dds_fast_bc7_batch_complete/1' and footer['completed'] == len(requests)
            and footer['inputSHA256'] == receipt['inputSHA256'] and footer['binarySHA256'] == binding['binarySHA256'], 'actual batch header/footer differs')
    require(len({r['id'] for r in requests}) == len(requests), 'duplicate batch request')
    selected = trace['recordId']; members = []
    for request, result in zip(requests, result_rows[1:-1]):
        require(request['id'] == result['id'], 'batch request/result order differs')
        require(request['role'] in ('colour', 'mask') and re.fullmatch('[0-9a-f]{128}', request['rgbaHex'])
                and (request['role'] == 'colour' and 'pairedAlphaHex' not in request
                     or request['role'] == 'mask' and re.fullmatch('[0-9a-f]{32}', request.get('pairedAlphaHex', ''))),
                'actual batch native input layout/role differs')
        if request['id'] == selected:
            require(request['role'] == ('mask' if option['originalAlphaBlockSHA256'] else 'colour'), 'selected original semantic role differs')
            require(result['sourceRGBA_SHA256'] == hashlib.sha256(bytes.fromhex(request['rgbaHex'])).hexdigest()
                    == option['sourceNativePixelSHA256'], 'owned original source request differs')
            alpha = request.get('pairedAlphaHex')
            require(result.get('pairedAlpha_SHA256') == (hashlib.sha256(bytes.fromhex(alpha)).hexdigest() if alpha is not None else None), 'owned paired-alpha request differs')
            require((alpha is None and option['originalAlphaBlockSHA256'] == [])
                    or (alpha is not None and hashlib.sha256(bytes.fromhex(alpha)).hexdigest() in option['originalAlphaBlockSHA256']),
                    'fit used a synthetic or unrelated original alpha context')
            members = result['candidates']
    matches = [c for c in members if c['payloadHex'] == payload.hex()
               and [c['mode'], c['rotation'], c['indexSelector']] == option['configuration']]
    require(option['fitRequestSHA256'] == selected and matches, 'owned block is not an intact returned member')
    for candidate in matches:
        require(re.fullmatch('[0-9a-f]{128}', candidate['decodedNativeRGBAHex']) is not None,
                'returned native decoder bytes missing')
    return bytes.fromhex(matches[0]['decodedNativeRGBAHex'])


def replay_native(evidence, proof, target, item, binding):
    count = item['width'] // 4 * (item['height'] // 4)
    grid_name, grid_path = evidence.output(proof['nativeChoiceGrid']['source'], proof['nativeChoiceGrid']['sha256'], job=True)
    require(grid_path.stat().st_size == count * 4, 'native grid length differs')
    grid = struct.unpack('<' + 'i' * count, grid_path.read_bytes())
    options = proof['selectedOptions']
    require(options and all(0 <= n < len(options) for n in grid), 'native grid has hole/unknown index')
    owner_name, owner_path = evidence.output(proof['ownedSelectedBlocks']['source'], proof['ownedSelectedBlocks']['sha256'], job=True)
    owned = {}
    for row in lines(owner_path, maximum=1024 * 1024 * 1024):
        offset = row['nativeByteOffset']; require(type(offset) is int and offset >= 148 and (offset - 148) % 16 == 0, 'owned native offset invalid')
        n = (offset - 148) // 16; require(n < count and n not in owned, 'duplicate/out-of-bounds owned block')
        option = options[grid[n]]
        require(option['kind'] == 'owned_mode4_5' and all(row[k] == v for k, v in option.items()), 'owned row differs from native grid option')
        payload = bytes.fromhex(row['payloadHex']); require(len(payload) == 16 and hashlib.sha256(payload).hexdigest() == option['payloadSHA256'], 'owned payload differs')
        mode = next((m for m in range(8) if payload[0] & (1 << m)), None)
        config = option['configuration']
        require(config in CONFIGS and mode == config[0] and mode in (4, 5), 'owned mode/config differs')
        require(config[1:] == ([payload[0] >> 5 & 3, payload[0] >> 7] if mode == 4 else [payload[0] >> 6 & 3, 0]),
                'native rotation/selector bits differ')
        check_batch(evidence, option, payload, binding)
        owned[n] = payload
    require(set(owned) == {n for n, c in enumerate(grid) if options[c]['kind'] == 'owned_mode4_5'}, 'owned native coverage omitted/extra')
    pool = proof['officialPool']; require([r['alphaWeight'] for r in pool] == [1, 4, 8, 16, 32, 64], 'official six-source recipe differs')
    official = [o for o in options if o['kind'] == 'official_whole_same_offset']
    initial_options = [o for o in options if o['kind'] == 'bound_initial_official_candidate']
    require(len(options) <= count + 7 and len(official) == 6 and sorted(map(t.digest, official)) == sorted(map(t.digest, pool))
            and len(initial_options) <= 1
            and len([o for o in options if o['kind'] == 'owned_mode4_5']) == len(owned)
            and len({grid[n] for n in owned}) == len(owned), 'native option membership/coverage exceeds actual bounded selection')
    source_streams = {}
    target_binding = t.codec_raw_binding(target, item)
    changed_hash, changed_count = hashlib.sha256(), 0
    with contextlib.ExitStack() as stack:
        final_stream, header = stack.enter_context(t.codec_dds_stream(target, target_binding, item))
        for index, option in enumerate(options):
            if option['kind'] == 'owned_mode4_5':
                continue
            require(option['kind'] in ('official_whole_same_offset', 'bound_initial_official_candidate'), 'unknown native contribution')
            if option['kind'] == 'official_whole_same_offset':
                require(option in pool and option['member'] == 'payload.dds' and option['container'] == 'zip', 'official contribution not in exact pool')
                name, path = evidence.output(option['archive'], option['archive_sha256'], job=True)
                desc = evidence.inputs[name]
                require(desc['storage'] == 'zip' and desc['ddsSHA256'] == option['payload_sha256'] and desc['ddsBytes'] == option['payload_bytes'], 'official archive/member identity differs')
            else:
                name = evidence.generic['initialOptions'].get(option['path']); require(name is not None, 'initial BC7 option unbound')
                path = evidence.named(name, option['sha256'], raw=True); desc = evidence.inputs[name]
                initial = evidence.read('initialMapping'); recipe = evidence.read('recipe')
                initial_rows = [r for r in initial['files'] if r['source'] == proof['source']['path']]
                require(len(initial_rows) == 1 and initial_rows[0]['format'] == 'BC7_UNORM'
                        and option['sha256'] == initial_rows[0]['newSHA256']
                        and option['path'].replace('\\', '/') == recipe['candidateInput'].rstrip('/') + '/' + initial_rows[0]['target']
                        and option['mappingSHA256'] == evidence.inputs[evidence.generic['initialMapping']]['sha256'],
                        'initial option is not the exact original mapped BC7 page')
            stream, source_header = stack.enter_context(t.codec_dds_stream(path, desc, item))
            require(source_header == header, 'official/initial/final header differs')
            source_streams[index] = stream
        require(proof['base']['sha256'] == pool[0]['payload_sha256'] and proof['base']['archive'] == pool[0]['archive']
                and proof['base']['headerSHA256'] == hashlib.sha256(header).hexdigest(), 'base/header differs')
        base_index = next((i for i, value in enumerate(options) if value == pool[0]), None)
        require(base_index in source_streams, 'exact official base missing')
        for start in range(0, count, 65536):
            length = min(65536, count - start)
            raw = {i: stream.read(length * 16) for i, stream in source_streams.items()}; final = final_stream.read(length * 16)
            for k in range(length):
                n = start + k; option_index = grid[n]; expected = owned[n] if n in owned else raw[option_index][k * 16:k * 16 + 16]
                actual = final[k * 16:k * 16 + 16]; require(expected == actual, 'final block differs from exact native member')
                if actual != raw[base_index][k * 16:k * 16 + 16]:
                    changed_hash.update(struct.pack('<Q', 148 + n * 16)); changed_count += 1
    return {'blocks': count, 'changedBlocks': changed_count, 'derivedChangedNativeOffsetsSHA256': changed_hash.hexdigest()}


def decoder_snapshot(inventory):
    """Hash/stat the current host roots; private provenance paths are not opened."""
    files = inventory['files']; require(files and inventory['inventorySHA256'] == t.digest(files), 'decoder inventory digest differs')
    roles = {r['role']: r['sha256'] for r in files.values()}
    require(len(roles) == len(files), 'duplicate decoder role')
    site = Path(sysconfig.get_path('platlib'))
    roots = {key: site / key for key in ('PIL', 'numpy', 'numpy.libs', 'pillow.libs')}
    actual, identities = {}, {}
    for key, root in roots.items():
        if root.exists():
            root = t.canonical_absolute(root)
            for path in root.rglob('*'):
                if path.is_file() and path.suffix.lower() in ('.py', '.pyc', '.pyd', '.dll'):
                    path = t.canonical_absolute(path); role = key + '/' + path.relative_to(root).as_posix()
                    identities[role] = stamp(path); actual[role] = identities[role][0]
    for path in (Path(sys.executable), Path(sys.base_prefix) / ('python' + str(sys.version_info.major) + str(sys.version_info.minor) + '.dll')):
        if path.is_file():
            path = t.canonical_absolute(path); role = 'python/' + path.name
            identities[role] = stamp(path); actual[role] = identities[role][0]
    require(actual == roles and inventory['bytecodeWritesDisabled'] is True and sys.dont_write_bytecode,
            'actual executing decoder/interpreter tree differs')
    return identities


def host_decoder(inventory):
    before = decoder_snapshot(inventory)
    from PIL import Image
    require(Image.__version__ == inventory['Pillow'], 'actual Pillow version differs')
    return Image, before


def native_pixels(logical, width, height, item, index, channels):
    bw = item['width'] // 4; bx, by = index % bw, index // bw
    padding = item['height'] - height
    data = bytearray()
    for row in range(4):
        top = item['height'] - 1 - (by * 4 + row) - padding
        for col in range(4):
            left = bx * 4 + col
            if 0 <= top < height and left < width:
                start = (top * width + left) * channels; data.extend(logical[start:start + channels])
            else:
                data.extend(bytes(channels))
    return bytes(data)


def paired_original_sources(aliases):
    # The actual producer records the first alias for each identical source SHA.
    # All aliases still contribute their original alpha blocks and frame gates.
    result = {}
    for alias in aliases:
        context = alias['context']
        result.setdefault(context['pairedOriginalColourSHA256'], context['pairedOriginalColour'])
    return result


def original_pixels(evidence, proof, target, item):
    Image, decoder_before = host_decoder(proof['dependencies'])
    def image_bytes(path, alpha=False):
        with Image.open(path) as image:
            require(image.mode == 'RGBA' and image.size == (item['logicalWidth'], item['logicalHeight']), 'original RGBA dimensions changed')
            image.load()
            return image.getchannel('A').tobytes() if alpha else image.tobytes()
    original = evidence.original(proof['source']['path'], proof['source']['sha256'])
    rgba = image_bytes(original); require(hashlib.sha256(rgba).hexdigest() == proof['source']['pixelSHA256'], 'original logical RGBA identity differs')
    physical = proof['physicalEncoderInput']; require(physical['exactOriginalPixelsPlusTransparentPadding'] is True, 'encoder source pixel boundary missing')
    _, physical_path = evidence.output(physical['source'], physical['sha256'], job=True)
    with Image.open(physical_path) as prepared:
        require(prepared.mode == 'RGBA' and prepared.size == (item['width'], item['height']), 'prepared input geometry/mode differs')
        prepared.load(); pad_top = item['height'] - item['logicalHeight']
        for top in range(item['height']):
            source_top = top - pad_top
            expected = bytes(item['width'] * 4) if source_top < 0 else rgba[source_top * item['logicalWidth'] * 4:(source_top + 1) * item['logicalWidth'] * 4] + bytes((item['width'] - item['logicalWidth']) * 4)
            require(prepared.crop((0, top, item['width'], top + 1)).tobytes() == expected, 'prepared input resampled/changed original pixels or padding')
    _, owner_path = evidence.output(proof['ownedSelectedBlocks']['source'], proof['ownedSelectedBlocks']['sha256'], job=True)
    owned_rows = list(lines(owner_path, maximum=1024 * 1024 * 1024))
    with target.open('rb') as stream:
        tiny_header = bytearray(stream.read(148))
    struct.pack_into('<III', tiny_header, 12, 4, 4, 16)
    for row in owned_rows:
        n = (row['nativeByteOffset'] - 148) // 16
        pixels = native_pixels(rgba, item['logicalWidth'], item['logicalHeight'], item, n, 4)
        require(hashlib.sha256(pixels).hexdigest() == row['sourceNativePixelSHA256'], 'owned original native RGBA differs')
        # The same independent Pillow DDS decoder sees each intact 4x4 member.
        # This also checks the worker's retained native decoded bytes, rather
        # than trusting an arbitrary decodedNativeRGBAHex field.
        decoded_native = check_batch(evidence, row, bytes.fromhex(row['payloadHex']), proof['fitter'])
        import io
        with Image.open(io.BytesIO(bytes(tiny_header) + bytes.fromhex(row['payloadHex']))) as tiny:
            tiny.load()
            require(tiny.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes() == decoded_native,
                    'intact owned block independent native decode differs')
    del rgba
    aliases = proof['aliases']
    needed = paired_original_sources(aliases) if proof['role'] == 'mask' else {}
    contexts = {r['originalSHA256']: r for r in proof['pairedOriginalAlphaContexts']}
    require(len(contexts) == len(proof['pairedOriginalAlphaContexts']) and set(contexts) == set(needed), 'original paired-alpha context omitted/extra')
    for fingerprint, path in needed.items():
        row = contexts[fingerprint]; require(row['source'] == path, 'paired original path differs')
        alpha = image_bytes(evidence.original(path, fingerprint), alpha=True)
        require(hashlib.sha256(alpha).hexdigest() == row['originalAlphaSHA256'], 'original logical alpha plane differs')
        _, physical = evidence.output(row['cache'], row['physicalAlphaSHA256'], job=True)
        require(physical.stat().st_size == item['width'] * item['height'], 'physical alpha cache dimensions differ')
        with physical.open('rb') as stream:
            for top in range(item['height']):
                actual = stream.read(item['width']); source_top = top - (item['height'] - item['logicalHeight'])
                expected = bytes(item['width']) if source_top < 0 else alpha[source_top * item['logicalWidth']:(source_top + 1) * item['logicalWidth']] + bytes(item['width'] - item['logicalWidth'])
                require(actual == expected, 'physical original alpha/padding differs')
        indexes = [i for i, a in enumerate(aliases) if a['context']['pairedOriginalColourSHA256'] == fingerprint]
        for owned in owned_rows:
            blocks = owned['originalAlphaBlockSHA256']; require(len(blocks) == len(aliases), 'joint original alpha block coverage differs')
            n = (owned['nativeByteOffset'] - 148) // 16
            digest = hashlib.sha256(native_pixels(alpha, item['logicalWidth'], item['logicalHeight'], item, n, 1)).hexdigest()
            require(all(blocks[i] == digest for i in indexes), 'joint original native alpha block differs')
        del alpha
    with Image.open(target) as image:
        require(image.format == 'DDS' and image.mode == 'RGBA' and image.size == (item['width'], item['height']), 'actual complete DDS decoder differs')
        image.load(); decoded = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes()
        require(hashlib.sha256(decoded).hexdigest() == proof['candidate']['decodedPixelSHA256'], 'actual complete DDS pixels differ')
    require(decoder_before == decoder_snapshot(proof['dependencies']), 'executing decoder/interpreter changed before/end')


def source_closure(evidence, proof, recipe, gates):
    names = evidence.generic['sources']
    require(set(names) == SOURCES and set(proof['sourceBindings']) == SOURCES and recipe['sourceBindings'] == proof['sourceBindings'], 'exact seven-source closure differs')
    for filename, name in names.items():
        row = evidence.inputs[name]
        require(row['basis'] == 'source-export' and row['source'] == t.REL + '/conversion/' + filename
                and row['sha256'] == proof['sourceBindings'][filename], 'executed producer import differs')
    codec = evidence.named(names['block_codec.py'])
    require(proof['codecIdentity'] == {'rawSHA256': t.sha(codec), 'originalNormalizedLFSHA256': hashlib.sha256(codec.read_bytes().replace(b'\r\n', b'\n')).hexdigest()}
            and proof['codecIdentity']['originalNormalizedLFSHA256'] == CODEC_ORIGINAL, 'raw export/original codec identity differs')
    require(proof['gateSettings'] == gates and proof['gateSettingsSHA256'] == recipe['gateSettingsSHA256'] == t.digest(gates), 'quality gates changed')
    require(recipe['schema'] == 'troop_dds_corpus_repair_recipe/1' and recipe['sourceCommit'] == proof['sourceCommit']
            and re.fullmatch('[0-9a-f]{40}', proof['sourceCommit']) and proof['sourceCommit'] != '0' * 40
            and recipe['budgets'] == BUDGETS and recipe['maskSelectionPolicy'] in ('sse', 'tail_then_sse')
            and recipe['maskSecondaryPolicy'] == 'raw_alpha_sse_then_original_alpha_weighted_ba_sse', 'recipe/schema/ranking/budget differs')
    planner = evidence.named(names['corpus_repair.py'])
    census_pin = t.literal_assignment(planner, 'COHORTS_SHA')
    require(evidence.inputs[evidence.generic['cohorts']]['sha256'] == census_pin, 'frozen original cohort census differs')
    correspondence = evidence.generic['recipeInputs']
    require(set(correspondence) == set(recipe['namedInputs']), 'actual recipe inputs incomplete')
    for role, row in recipe['namedInputs'].items():
        t.codec_relative(row['source']); evidence.named(correspondence[role], row['sha256'])
    require(correspondence['mapping'] == evidence.generic['initialMapping'] and correspondence['cohorts'] == evidence.generic['cohorts'],
            'recipe/corpus context role differs')
    baseline = evidence.inputs[correspondence['baselineIndex']]
    require(baseline['basis'] == 'baseline-index' and baseline['source'] == 'index.json'
            and baseline['sha256'] == evidence.package['baselineIndexSHA256'], 'recipe original baseline differs')
    encoder = recipe['encoder']
    require(encoder['backend'] == 'gpu' and encoder['adapterIndex'] == 0 and encoder['gpu'] and encoder['driver'], 'encoder backend/device identity absent')
    pin = t.codec_read(evidence.named(evidence.generic['encoderPin']))
    require(evidence.inputs[evidence.generic['encoderPin']]['basis'] == 'source-export'
            and evidence.inputs[evidence.generic['encoderPin']]['source'] == t.REL + '/conversion/encoder-pin.json',
            'official encoder pin is outside exact release export')
    evidence.named(evidence.generic['encoder'], pin['sha256'])
    for option in proof['officialPool']:
        weight = option['alphaWeight']; timing = option['timing']; settings = timing['settings']
        require(option['encoder'] == encoder and timing['backend'] == 'gpu' and timing['bc7AlphaWeight'] == weight,
                'official pool encoder/weight differs')
        expected = {'format': 'BC7_UNORM', 'mipLevels': 1, 'forceDx10': True, 'vflip': True,
                    'ignoreSrgb': True, 'separateAlpha': False, 'premultiply': False, 'backend': 'gpu',
                    'adapterIndex': 0, 'compressionBackend': 'gpu', 'alphaModeFromEncoder': 1,
                    'headerNormalized': False, 'alphaWeight': weight, 'uniformBcWeights': False, 'singleProc': True}
        require(settings == expected, 'actual generic official settings differ')
    t.check_codec_dependency_inputs(evidence.paths, evidence.inputs, evidence.package,
                                    evidence.package['producerProof'], proof['dependencies'])
    require(recipe['dependencyInventorySHA256'] == proof['dependencies']['inventorySHA256']
            and len({r['path'] for r in recipe['dependencyFiles']}) == len(recipe['dependencyFiles'])
            and {r['path']: r['sha256'] for r in recipe['dependencyFiles']}
                == {path: row['sha256'] for path, row in proof['dependencies']['files'].items()},
            'actual declared producer decoder dependency closure differs')
    before, after = evidence.read('before'), evidence.read('after')
    require(before and before == after, 'full original/runtime bindings before/end differ')
    t.check_codec_binding_inputs(evidence.inputs, evidence.package, evidence.package['producerProof'], before)


def check_page(paths, inputs, package, proof, target, item, gates, initial, final):
    """Complete portable generic page check; all global release gates still apply."""
    require(package['kind'] == KIND and proof.get('schema') == SCHEMA and proof.get('producerScope') == 'generic_corpus', 'pilot/generic contract relabeling')
    require(proof.get('passed') is True and proof.get('DIAGNOSTIC_ONLY') is False and proof.get('nativePayloadProof') is True
            and proof.get('sourceInputsBeforeAfterStable') is True and proof.get('liveAcceptance') == 'PENDING', 'actual native page proof incomplete')
    require(proof['source']['sha256'] == item['oldSHA256'] and proof['source']['logicalWidth'] == item['logicalWidth']
            and proof['source']['logicalHeight'] == item['logicalHeight'] and proof['candidate']['sha256'] == item['newSHA256']
            and proof['candidate']['format'] == item['format'] == 'BC7_UNORM'
            and all(proof['candidate'][k] is True for k in ('headerUnchanged', 'allBlocksExactlySelected', 'changedSetExactlyListed')),
            'original layout/final candidate proof differs')
    evidence = Evidence(paths, inputs, package)
    require(evidence.generic['jobPrefix'] == 'jobs/' + item['oldSHA256'], 'producer job namespace differs')
    recipe = evidence.read('recipe'); require(inputs[evidence.generic['recipe']]['sha256'] == proof['recipeSHA256'], 'actual recipe binding differs')
    source_closure(evidence, proof, recipe, gates)
    census = evidence.read('cohorts'); alias_rows(proof, item, initial, final, census)
    require(proof['source']['path'] == proof['aliases'][0]['context']['source'], 'canonical original source alias differs')
    binding = check_build(evidence, proof, recipe)
    frame_count = check_frames(proof, item, evidence)
    require(proof['baseKind'] == 'official-selected', 'unknown generic native base')
    result = replay_native(evidence, proof, target, item, binding)
    require(proof['candidate']['headerSHA256'] == t.codec_raw_binding(target, item)['headerSHA256'], 'exact candidate header differs')
    original_pixels(evidence, proof, target, item)
    evidence.close()
    return {**result, 'frameVisits': frame_count, 'scope': 'Actual generic source/native bytes/original pixel and frame identity replay; complete global gates and live acceptance remain separate'}


def output_budget(recipe, computed):
    root = recipe['outputRoot'].replace('\\', '/')
    require(root == EXTERNAL, 'unreviewed output root')
    require(recipe['treeMode'] == 'copy', 'filesystem copy/hardlink mode differs')
    policy = recipe['diskPolicy']
    require(computed['schema'] == 'troop_dds_corpus_disk_plan/1'
            and computed['compressionSavingsAssumed'] is False and computed['hardlinkSavingsAssumed'] is False,
            'computed storage plan missing or assumes savings')
    fields = ('officialArchiveCeilingBytes', 'privatePhysicalPngCeilingBytes', 'originalAlphaCacheBytes',
              'finalCandidateTreeBytes', 'retainedRepairedDDSBytes', 'fitCacheCeilingBytes', 'fitProofCeilingBytes',
              'frameReportCeilingBytes', 'ownedSelectedProofCeilingBytes', 'peakTemporaryBytes')
    require(all(type(computed[k]) is int and computed[k] >= 0 for k in fields), 'storage ceiling malformed')
    require(computed['maximumAdditionalBytes'] == sum(computed[k] for k in fields), 'cumulative storage ceiling understated')
    require(type(policy['reserveBytes']) is int and policy['reserveBytes'] >= 1024 ** 3
            and type(policy['temporaryBytes']) is int and computed['peakTemporaryBytes'] <= policy['temporaryBytes'] <= 2 * 1024 ** 3
            and policy['temporaryBytes'] > 0 and type(policy['maximumAdditionalBytes']) is int
            and computed['maximumAdditionalBytes'] <= policy['maximumAdditionalBytes'] <= 1024 ** 4,
            'declared cumulative/temp/reserve budget inadequate')
    require(type(recipe['maximumBlocksPerStage']) is int and 1 <= recipe['maximumBlocksPerStage'] <= 1048576
            and computed['maximumBlocksPerStage'] == recipe['maximumBlocksPerStage']
            and 0 < recipe['stageSeconds'] <= 3600, 'unreviewed resource caps')


def expected_disk_plan(evidence, recipe, initial):
    """Recompute producer's ceilings from frozen original identities, not claims."""
    index = t.codec_read(evidence.named(evidence.generic['recipeInputs']['baselineIndex']))
    records = evidence.read('artInventory')
    require(evidence.inputs[evidence.generic['artInventory']]['sha256'] == index['artInventorySHA256'],
            'original art inventory differs')
    census = evidence.read('cohorts')
    by_sha = {}
    for row in initial['files']:
        by_sha.setdefault(row['oldSHA256'], []).append(row)
    raw = archives = prepared = alpha = repaired = requests = failed_frames = maximum_page = 0
    failed_shas, standing_visits = set(), 0
    for cohort in census['cohorts']:
        fingerprint = cohort['sourcePNG_SHA256']
        require(fingerprint in by_sha and fingerprint not in failed_shas, 'unknown/duplicate original failed cohort')
        failed_shas.add(fingerprint)
        rows = sorted(by_sha[fingerprint], key=lambda r: r['target'])
        aliases = cohort['aliases']
        require(cohort['aliasCount'] == len(aliases) == len(rows)
                and {a['source'] for a in aliases} == {r['source'] for r in rows}, 'disk cohort alias coverage differs')
        item = rows[0]
        role = 'mask' if item['role'] == 'mask' else 'colour'
        lookup = {a['source']: a for a in aliases}
        require({r['role'] for r in rows} <= ({'mask'} if role == 'mask' else {'colour', 'white-companion'}),
                'disk original role differs')
        for row in rows:
            context = lookup[row['source']]
            require(context['oldSHA256'] == row['oldSHA256'] and context['target'] == row['target']
                    and context['currentDDS_SHA256'] == row['newSHA256']
                    and context['logicalDimensions'] == [row['logicalWidth'], row['logicalHeight']]
                    and context['physicalDimensions'] == [row['width'], row['height']], 'disk original context differs')
        width, height = item['width'], item['height']
        require(type(width) is int and type(height) is int and 0 < min(width, height) and max(width, height) <= 4096,
                'disk source dimensions outside bounded scope')
        page = width * height; maximum_page = max(maximum_page, page)
        contexts = len({a['pairedOriginalColourSHA256'] for a in aliases}) if role == 'mask' else 1
        require(contexts > 0, 'disk original alpha contexts omitted')
        raw += 6 * (page + 148); archives += 6 * (page + page // 1000 + 65536)
        prepared += page * 4 + page // 100 + 65536
        alpha += contexts * page if role == 'mask' else 0
        requests += min(recipe['maximumBlocksPerStage'], page // 16) * contexts
        repaired += page + 148
        for context in aliases:
            count = len(context_frames(context, item, evidence))
            failed_frames += count
            if context['frameContext']['kind'] == 'standing':
                standing_visits += count
    converted = {r['source'] for r in initial['files']}
    tree = sum(r['payloadBytes'] + 148 for r in initial['files'])
    for path, entry in records.items():
        t.codec_relative(path)
        require(type(entry['bytes']) is int and entry['bytes'] >= 0, 'original inventory byte length malformed')
        if path not in converted:
            tree += entry['bytes']
    final_visits = standing_visits
    for path, entry in records.items():
        if path.endswith('/frames.tsv'):
            table = evidence.original(path, entry['sha256'])
            with table.open(encoding='utf-8-sig') as stream:
                final_visits += max(0, sum(1 for _ in stream) - 1)
    options = requests * 138
    components = {'officialRawDDSBytes': raw, 'officialArchiveCeilingBytes': archives,
                  'privatePhysicalPngCeilingBytes': prepared, 'originalAlphaCacheBytes': alpha,
                  'finalCandidateTreeBytes': tree, 'retainedRepairedDDSBytes': repaired,
                  'fitCacheCeilingBytes': options * 160 + requests * 3 * 2048 + 64 * 1024 ** 2,
                  'fitProofCeilingBytes': options * 640 + requests * 3 * 1024,
                  'frameReportCeilingBytes': (failed_frames * 5 + final_visits) * 16384,
                  'ownedSelectedProofCeilingBytes': requests * 4096,
                  'peakTemporaryBytes': maximum_page * 12 + 128 * 1024 ** 2}
    return {'schema': 'troop_dds_corpus_disk_plan/1', **components,
            'maximumAdditionalBytes': sum(v for k, v in components.items() if k != 'officialRawDDSBytes'),
            'compressionSavingsAssumed': False, 'hardlinkSavingsAssumed': False,
            'maximumBlocksPerStage': recipe['maximumBlocksPerStage'], 'requestCeilingPerStage': requests}


def corpus_closure(evidence, initial, final, proof):
    """Bind real receipts, complete aliases and raw-alpha reports, not PASS labels."""
    recipe = evidence.read('recipe'); corpus = evidence.read('corpusReceipt'); supplemental = evidence.read('supplemental')
    before, after = evidence.read('before'), evidence.read('after')
    require(corpus['schema'] == 'troop_dds_corpus_repair_receipt/1' and corpus['passed'] is True and corpus['liveAcceptance'] == 'PENDING'
            and corpus['sourceCommit'] == proof['sourceCommit'] and corpus['recipeSHA256'] == proof['recipeSHA256']
            and corpus['mappingSHA256'] == evidence.inputs[evidence.generic['finalMapping']]['sha256']
            and corpus['allInputBindingsUnchanged'] is True and before == after and before
            and corpus['inputBindingsBeforeSHA256'] == evidence.inputs[evidence.generic['before']]['sha256']
            and corpus['inputBindingsAfterSHA256'] == evidence.inputs[evidence.generic['after']]['sha256']
            and corpus['supplementalReceiptSHA256'] == evidence.inputs[evidence.generic['supplemental']]['sha256'], 'final corpus closure differs')
    require(final['complete'] is True and final['schema'] == initial['schema'] == 'troop_dds_conversion/1', 'mapping not complete')
    original_rows = {r['source']: r for r in initial['files']}; final_rows = {r['source']: r for r in final['files']}
    require(len(original_rows) == len(initial['files']) and len(final_rows) == len(final['files']) and set(original_rows) == set(final_rows), 'complete mapped source set differs')
    groups = {}
    census = evidence.read('cohorts')
    repaired_sources = {c['sourcePNG_SHA256'] for c in census['cohorts']}
    require(len(repaired_sources) == len(census['cohorts']), 'duplicate original repair cohort')
    for source, row in final_rows.items():
        old = original_rows[source]
        require(all(row[k] == old[k] for k in ('source', 'target', 'oldSHA256', 'role', 'logicalWidth', 'logicalHeight', 'width', 'height')), 'original mapped identity changed')
        prior = groups.setdefault(row['oldSHA256'], row['newSHA256']); require(prior == row['newSHA256'], 'shared-source output identity diverged')
        require((row.get('corpusRepair') is not None) == (row['oldSHA256'] in repaired_sources), 'final producer cohort coverage missing/extra')
        if row['oldSHA256'] not in repaired_sources:
            require(all(row[k] == old[k] for k in ('newSHA256', 'format', 'payloadBytes')), 'unrepaired original candidate was changed')
    require(corpus['sharedSourceIdentityGroups'] == len(groups) and corpus['counts']['mapped_paths'] == len(final_rows)
            and corpus['counts']['source_sha_groups'] == len(groups) and corpus['counts'] == recipe['expectedCounts']
            and corpus['counts']['failed_source_jobs'] == len(repaired_sources)
            and corpus['counts']['affected_alias_paths'] == sum(r['oldSHA256'] in repaired_sources for r in final_rows.values()),
            'complete corpus count differs')
    require(supplemental['schema'] == 'troop_dds_corpus_supplemental_gate/1' and supplemental['passed'] is True
            and supplemental['failures'] == [] and supplemental['liveAcceptance'] == 'PENDING'
            and supplemental['gateSettingsSHA256'] == proof['gateSettingsSHA256'], 'supplementary corpus verdict differs')
    visits = 0
    for filename, fingerprint in supplemental['frameReports'].items():
        require(filename in ('frame-quality.jsonl', 'standing-frame-quality.jsonl'), 'unknown final report')
        _, path = evidence.output(filename, fingerprint)
        for row in lines(path, maximum=8 * 1024 ** 3):
            require(row['passed'] is True and row['failures'] == [], 'final original frame gate RED')
            for channel in ('blue', 'alpha'):
                metric = row['maskVisibleWeighted'][channel]
                require(0 <= metric['mae'] <= 3 and 0 <= metric['p99'] <= 24, 'final mask B/A gate RED')
            visits += 1
    require(set(supplemental['frameReports']) == {'frame-quality.jsonl', 'standing-frame-quality.jsonl'}
            and visits == supplemental['frameVisits'], 'supplementary frame coverage differs')
    _, raw_path = evidence.output('final-mask-raw-alpha.jsonl', supplemental['maskRawAlphaReportSHA256'])
    masks = {(r['oldSHA256'], r['newSHA256']) for r in final['files'] if r['role'] == 'mask'}
    observed = set()
    for row in lines(raw_path):
        key = row['sourceSHA256'], row['candidateSHA256']
        require(key in masks and key not in observed and row['passed'] is True, 'raw final mask omitted/duplicate/foreign')
        observed.add(key)
        require(set(row['rawAlpha']) == {'allPixels', 'nonzeroSourcePixels'}, 'raw alpha scopes omitted')
        for metrics in row['rawAlpha'].values():
            require(0 <= metrics['max'] <= 64 and 0 <= metrics['mae'] <= 2 and 0 <= metrics['p99'] <= 24, 'raw final alpha gate RED')
    require(observed == masks and len(observed) == supplemental['uniqueActualMaskDecodes'], 'raw mask source/candidate coverage differs')
    computed = evidence.read('diskPlan')
    require(computed == expected_disk_plan(evidence, recipe, initial), 'computed cumulative disk plan differs from original scope')
    output_budget(recipe, computed)


def verify_package(stage, baseline, item, gates, binding):
    """Future exact plan-table hook; no modification of the produced mapping."""
    require(binding['kind'] == KIND, 'unknown aggregate dispatch kind')
    derived = dict(item, codecException=binding)
    package, _ = t.codec_package(stage, derived)
    require(package['kind'] == KIND and package['baselineIndexSHA256'] == t.sha(baseline / 'index.json')
            and package['gateSettings'] == gates and package['gateSettingsSHA256'] == t.digest(gates), 'package original context/gates differ')
    paths = t.codec_inputs(stage, baseline, package); inputs = package['namedInputs']; generic = package['generic']
    proof = t.codec_read(paths[package['producerProof']]); evidence = Evidence(paths, inputs, package)
    initial, final = evidence.read('initialMapping'), evidence.read('finalMapping')
    require(generic['proofRelative'] == generic['jobPrefix'] + '/receipt.json', 'actual proof output path differs')
    rows = [r for r in final['files'] if r['oldSHA256'] == item['oldSHA256']]
    require(rows and all(r.get('corpusRepair') == {'proof': generic['proofRelative'], 'proofSHA256': inputs[package['producerProof']]['sha256'],
                                                 'sourceSHA256': item['oldSHA256']} for r in rows), 'actual final mapping proof reference differs')
    require(package['producerSource'] == generic['sources']['corpus_producer.py'], 'generic producer source dispatch differs')
    target = t.secure(stage / 'bundle', item['target'])
    require(t.sha(target) == item['newSHA256'], 'exact bundled DDS hash differs')
    corpus_closure(evidence, initial, final, proof)
    result = check_page(paths, inputs, package, proof, target, item, gates, initial, final)
    evidence.close()
    require(t.codec_package(stage, derived)[0] == package and t.codec_inputs(stage, baseline, package) == paths,
            'package declaration changed before/end')
    return result


def aggregate(root, binding, mapping, mapping_sha):
    """Separate release index; the actual final producer mapping stays exact."""
    repaired = {}
    for row in mapping['files']:
        if row.get('corpusRepair') is not None:
            repaired.setdefault(row['oldSHA256'], []).append(row)
    if not repaired:
        require(binding is None, 'unexpected generic release index without repaired rows')
        return {}, set()
    require(binding is not None and binding['source'].startswith('evidence/codec/'), 'generic rows lack explicit release index')
    path = t.codec_ref(root, binding); index = t.codec_read(path)
    require(index['schema'] == 'troop_dds_corpus_native_release_evidence/1'
            and index['mappingSHA256'] == mapping_sha and set(index['groups']) == set(repaired),
            'generic index incomplete/extra/wrong final mapping')
    result, files = {}, {binding['source']}
    for fingerprint, declaration in index['groups'].items():
        require(re.fullmatch('[0-9a-f]{64}', fingerprint) is not None and declaration['kind'] == KIND,
                'unknown generic source group/kind')
        rows = sorted([r for r in mapping['files'] if r['oldSHA256'] == fingerprint], key=lambda r: r['target'])
        require(rows and all(r.get('corpusRepair') is not None and not r.get('codecException') for r in rows),
                'generic alias missing proof or mixes pilot/uniform contract')
        canonical = rows[0]
        package, package_files = t.codec_package(root, dict(canonical, codecException=declaration))
        require(package['namedInputs'][package['generic']['finalMapping']]['sha256'] == mapping_sha,
                'portable final mapping differs from actual unchanged release mapping')
        reference = canonical['corpusRepair']
        require(reference == {'proof': 'jobs/' + fingerprint + '/receipt.json',
                              'proofSHA256': package['namedInputs'][package['producerProof']]['sha256'],
                              'sourceSHA256': fingerprint}
                and all(r['corpusRepair'] == reference for r in rows), 'generic producer proof references diverge')
        result[fingerprint] = {'binding': declaration, 'item': canonical}
        files.update(package_files)
    t.codec_ref(root, binding)
    return result, files
