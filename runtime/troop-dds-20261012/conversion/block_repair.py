"""Guarded, narrow Vanguard page4 mask repair from reviewed exact-block evidence.

The fit diagnostic is an input, never a final-page verdict. Only a freshly
assembled native DDS which independently decodes and passes every unchanged
frame, supplemental channel and raw-alpha gate produces passed:true.
"""
import sys
sys.dont_write_bytecode = True
import os
os.environ['OMP_NUM_THREADS'] = '1'
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['MKL_NUM_THREADS'] = '1'
import argparse
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import stat
import struct

SELECTOR_SHA = 'a5e10d369e4dba04e3a91acb3b4ed737f8c6744e42ea9df6707bf1fdeed4f568'
ORIGINAL_CODEC_SHA = 'e78316766594da52ed9b393b234e15fdb96494936541b1cb107801930fa6850f'
SOURCE = 'BepInEx/plugins/ByzantineUnits/units/Vanguard/body_skirmisher/page4_m.png'
SOURCE_SHA = '207eb25cd12c5f5eef5c2034005bcf565029805ad0688a325323ff213074e36b'
COLOUR_SHA = 'e26e442f575779c63855b9de4c344e8267704a98605e0767d6c0cc58df867b0b'
FRAME_SHA = '894a357757b7973a9ed250efcd69ac2dc6fb9228ec56ee649ca739eef58eb006'
PINS = {
    'baselineIndex': '43343f686598ff6fa44f3c2792f3aeeabfcef693c870054467255f0d95a43064',
    'sourceMask': SOURCE_SHA, 'sourceColour': COLOUR_SHA, 'frames': FRAME_SHA,
    'officialRecipe': '5bba28d9bae2fdd6fc995e2d3807fd70f4752766510bd86deae3f116db4a5573',
    'baseProof': '987b8447364a89fa9ae462bab28a8be60d8a0db1f68a863ae5388b54a5a0b7e6',
    'baseDDS': 'e9661e653d65f0ef79aef5c89447cd20c40edd10a62df1c74a6512ad42aea3e0',
    'extractedBlocks': '3b02dc04928779f27dcf74c1b5d62d5914e2ddc74208027c2cb0293e13025843',
    'probeReport': 'e9d5c254104062a29318301e0c84ac59427c52922304aa70a155a0e1684b5b5b',
    'probeRows': 'ddfd334276b7b8042849abd8829d6b5ff3d518dc09d770803bcd4e68660c86ba',
    'virtualReport': 'd172ebd007853b631a3672dc53946a2b7c0b77b22c5ba33845ef689b1006a377',
    'virtualFrames': '902e88a0ad2907c4cd8c8cf49132ffcb72fdf1f7674ba393de287d2c7e9fd281',
    'tailEvidence': 'b736c600fa6b80e990e4c8d8651dcc7033b276f2ba1abc15b563984e2525ce18',
    'colourDDS': 'e59f24a1b8bf7c449754b48b58226de49284b95d188ec90c70a4d1c078f352b5',
}
ROLES = set(PINS) | {'baseChoices'}
SCHEMA = 'troop_dds_owned_mask_repair_recipe/1'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def lexical(path):
    path = Path(path)
    require('..' not in path.parts, 'Parent traversal refused')
    absolute = Path(os.path.abspath(path))
    for item in (*reversed(absolute.parents), absolute):
        try:
            info = item.lstat()
        except FileNotFoundError:
            continue
        require(not stat.S_ISLNK(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400,
                'Symlink/reparse ancestry refused')
    return absolute


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha(path):
    with lexical(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def matched(path, expected):
    require(re.fullmatch('[0-9a-f]{64}', str(expected)) is not None and sha(path) == expected,
            'Exact input SHA-256 differs: ' + str(path))


def contained(root, relative):
    root, rel = lexical(root), Path(relative)
    require(not rel.is_absolute() and '..' not in rel.parts and str(rel) not in ('', '.'),
            'Requires a nonempty contained relative path')
    path = lexical(root / rel)
    require(path.is_relative_to(root) and path.is_file(), 'Missing/escaped/nonregular input')
    return path


def read_json(path):
    def pairs(rows):
        result = {}
        for key, value in rows:
            require(key not in result, 'Duplicate JSON key')
            result[key] = value
        return result
    return json.loads(lexical(path).read_text(encoding='utf-8-sig'), object_pairs_hook=pairs)


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, lexical(path))
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def output_path(root, output, inputs):
    root, output = lexical(root), lexical(output)
    require(root.name == 'bc7-dds-20261012' and root.parent.name == '_work',
            'Requires the isolated DDS work namespace')
    namespace = root / 'conversion/block-proofs'
    require(output != namespace and output.is_relative_to(namespace) and not output.exists(),
            'Requires a fresh private block-proofs child')
    for value in inputs:
        path = lexical(value)
        require(not path.is_relative_to(output) and not output.is_relative_to(path),
                'Output/input overlap refused')
    require(not output.is_relative_to(root / 'baseline') and not output.is_relative_to(root / 'conversion/candidate'),
            'Immutable/canonical output refused')
    return output


def recipe_contract(recipe):
    require(recipe.get('schema') == SCHEMA and recipe.get('role') == 'mask' and recipe.get('source') == SOURCE,
            'Only exact reviewed Vanguard mask page4 is in scope')
    named = recipe.get('namedInputs', {})
    require(set(named) == ROLES, 'Complete exact named input inventory required')
    for role, row in named.items():
        require(set(row) == {'source', 'sha256', 'container'} and row['container'] == 'raw',
                'Recipe1 requires explicit raw regular files, not implicit archives')
        require(re.fullmatch('[0-9a-f]{64}', str(row['sha256'])) is not None, 'Malformed input hash')
        if role in PINS:
            require(row['sha256'] == PINS[role], 'Reviewed input identity changed: ' + role)
    require(named['sourceMask']['source'] == 'baseline/art/' + SOURCE,
            'Source mask identity/context differs')
    require(named['sourceColour']['source'] == 'baseline/art/' + SOURCE.replace('_m.png', '.png'),
            'Paired original colour identity/context differs')
    require(named['frames']['source'] == 'baseline/art/' + SOURCE.rsplit('/', 1)[0] + '/frames.tsv',
            'Original frame-table context differs')
    require(set(recipe.get('sourceBindings', {})) == {'block_repair.py', 'block_codec.py'},
            'Complete executed repair/codec source bindings required')
    require(recipe.get('selectorSHA256') == SELECTOR_SHA and recipe.get('originalCodecSHA256') == ORIGINAL_CODEC_SHA,
            'Original selector/codec provenance differs')
    require(re.fullmatch('[0-9a-f]{64}', str(recipe.get('dependencyInventorySHA256', ''))) is not None,
            'Actual decoder/NumPy dependency identity is required')
    require(re.fullmatch('[0-9a-f]{40}', str(recipe.get('sourceCommit', ''))) is not None,
            'Committed source identity is required')
    rows = recipe.get('replacements', [])
    require(len(rows) == 91 and sum(r.get('kind') == 'owned' for r in rows) == 90
            and sum(r.get('kind') == 'official' for r in rows) == 1,
            'Requires exactly90 reviewed owned plus one official block')
    return named, rows


def offset_contract(rows, width, height, total_length):
    offsets = []
    for row in rows:
        offset = row.get('nativeByteOffset')
        bx, by = row.get('blockTopDown', {}).get('x'), row.get('blockTopDown', {}).get('y')
        require(type(offset) is int and type(bx) is int and type(by) is int,
                'Native offset/coordinates must be exact integers')
        require(0 <= bx < width // 4 and 0 <= by < height // 4,
                'Replacement block outside physical page')
        require(offset == 148 + 16 * ((height // 4 - 1 - by) * (width // 4) + bx)
                and 148 <= offset <= total_length - 16 and (offset - 148) % 16 == 0,
                'Native offset/orientation differs from declared source block')
        require(type(row.get('payloadHex')) is str and re.fullmatch('[0-9a-f]{32}', row['payloadHex']) is not None,
                'Replacement requires exact16-byte payload')
        require(digest(bytes.fromhex(row['payloadHex'])) == row.get('payloadSHA256'), 'Payload hash differs')
        offsets.append(offset)
    require(offsets == sorted(set(offsets)), 'Replacement offsets must be sorted and unique')
    return offsets


def assemble(base, rows):
    offsets = offset_contract(rows, struct.unpack_from('<I', base, 16)[0],
                              struct.unpack_from('<I', base, 12)[0], len(base))
    result = bytearray(base)
    for row, offset in zip(rows, offsets):
        old = base[offset:offset + 16]
        require(digest(old) == row['oldPayloadSHA256'], 'Base block hash differs')
        payload = bytes.fromhex(row['payloadHex'])
        require(payload != old, 'Redundant replacement refused')
        result[offset:offset + 16] = payload
    verify_assembly(base, bytes(result), rows)
    return bytes(result)


def verify_assembly(base, result, rows):
    require(len(base) == len(result) and base[:148] == result[:148], 'Header/length changed')
    expected = {r['nativeByteOffset']: bytes.fromhex(r['payloadHex']) for r in rows}
    require(len(expected) == len(rows), 'Duplicate replacement offsets')
    for offset in range(148, len(base), 16):
        require(result[offset:offset + 16] == expected.get(offset, base[offset:offset + 16]),
                'Unlisted/native replacement block differs')
    changed = {offset for offset in range(148, len(base), 16)
               if base[offset:offset + 16] != result[offset:offset + 16]}
    require(changed == set(expected), 'Changed-set/list mismatch')


def native_block(header, payload, Image, np):
    tiny = bytearray(header)
    struct.pack_into('<III', tiny, 12, 4, 4, 16)
    with Image.open(io.BytesIO(bytes(tiny) + payload)) as image:
        return np.asarray(image.convert('RGBA')).copy()


def score_native(source, decoded, alpha, np):
    errors = abs(source[:, :, :2].astype(np.float32) - decoded[:, :, :2].astype(np.float32))
    errors *= alpha[:, :, None].astype(np.float32) / np.float32(255.)
    return float(np.square(errors).sum(dtype=np.float32))


def check_source_pixels(row, block, source, alpha, np):
    native, paired = source[::-1], alpha[::-1]
    require(digest(native.tobytes()) == row['sourceNativePixelSHA256'], 'Original mask pixels differ')
    require(digest(paired.tobytes()) == row['pairedAlphaNativeSHA256'], 'Original paired alpha differs')
    require(np.array_equal(native, np.asarray(block['maskRGBANativeRows'], dtype=np.uint8))
            and np.array_equal(paired, np.asarray(block['pairedColourAlphaNativeRows'], dtype=np.uint8)),
            'Extraction is not exact current original source context')
    return native, paired


def preflight(args):
    root, recipe_path = lexical(args.root), lexical(args.recipe)
    recipe = read_json(recipe_path)
    named, rows = recipe_contract(recipe)
    require(args.source_commit == recipe['sourceCommit'], 'Source commit differs from bound recipe')
    selector_path, quality_path = lexical(args.selector_source), lexical(args.quality_source)
    matched(selector_path, SELECTOR_SHA)
    source_root = lexical(__file__).parent
    source_paths = {name: contained(source_root, name) for name in recipe['sourceBindings']}
    for name, path in source_paths.items():
        matched(path, recipe['sourceBindings'][name])
    paths = {role: contained(root, row['source']) for role, row in named.items()}
    all_paths = list(paths.values()) + list(source_paths.values()) + [recipe_path, selector_path, quality_path]
    require(len({str(p).casefold() for p in all_paths}) == len(all_paths), 'Input/source path alias refused')
    require(len({(p.stat().st_dev, p.stat().st_ino) for p in all_paths}) == len(all_paths), 'Hardlink input alias refused')
    out = output_path(root, args.out, all_paths)
    for role, path in paths.items():
        matched(path, named[role]['sha256'])
    before = {str(p): sha(p) for p in all_paths}
    b = module(selector_path, 'reviewed_dds_selector')
    dependencies = b.dependency_inventory()
    require(dependencies['inventorySHA256'] == recipe['dependencyInventorySHA256'],
            'Actual source/decoder/NumPy dependency inventory differs')
    codec = module(source_paths['block_codec.py'], 'owned_bc7_codec')
    quality, gate_settings, gate_sha = b.load_quality(quality_path)
    index = read_json(paths['baselineIndex'])
    require(index.get('complete') is True and index.get('schema') == 'troop_dds_baseline/1', 'Incomplete capture')
    indexed = {r['source']: r['sha256'] for r in index['records']}
    for role in ('sourceMask', 'sourceColour', 'frames'):
        rel = named[role]['source'].removeprefix('baseline/art/')
        require(indexed.get(rel) == named[role]['sha256'], 'Original source/table not in immutable capture')
    official_recipe = read_json(paths['officialRecipe'])
    proof, probe, extracted, virtual = (read_json(paths[r]) for r in
                                      ('baseProof', 'probeReport', 'extractedBlocks', 'virtualReport'))
    require(proof.get('schema') == 'troop_dds_mask_block_selection_proof/1'
            and proof.get('candidateSHA256') == PINS['baseDDS']
            and proof.get('chosenNativeIndicesSHA256') == named['baseChoices']['sha256']
            and proof.get('recipeSHA256') == PINS['officialRecipe']
            and proof.get('sourceSHA256') == SOURCE_SHA and proof.get('sourceColourSHA256') == COLOUR_SHA,
            'Official-selected base proof/context differs')
    require(probe.get('schema') == 'troop_dds_owned_mask_codec_diagnostic/1'
            and probe.get('DIAGNOSTIC_ONLY') is True and probe.get('fullFrameProof') is False
            and probe.get('all90Complete') is True and probe.get('codecSHA256') == ORIGINAL_CODEC_SHA
            and probe.get('blockResults', {}).get('sha256') == PINS['probeRows'],
            'Exact original owned diagnostic evidence differs')
    require(virtual.get('schema') == 'troop_dds_owned_mask_virtual_fullpage/1'
            and virtual.get('DIAGNOSTIC_ONLY') is True and virtual.get('nativePayloadProof') is False
            and virtual.get('passed') is True and virtual.get('exactOriginalFrameCount') == 2500
            and virtual.get('codecSHA256') == ORIGINAL_CODEC_SHA
            and virtual.get('frameReport', {}).get('sha256') == PINS['virtualFrames'],
            'Exact diagnostic-only full-page feasibility evidence differs')
    require(extracted.get('schema') == 'troop_dds_irreducible_mask_blocks/1'
            and extracted.get('blockCount') == 90, 'Exact original extraction differs')
    blocks = {r['id']: r for r in extracted['blocks']}
    probe_rows = [read_json_line(line) for line in paths['probeRows'].read_text(encoding='utf-8').splitlines()]
    require(len(blocks) == len(probe_rows) == 90 and len({r['id'] for r in probe_rows}) == 90,
            'Missing/duplicate/unexpected owned source blocks')
    probed = {r['id']: r for r in probe_rows}
    virtual_owned = {r['block']: r for r in virtual['blockProvenance']}
    require(set(blocks) == set(probed) == set(virtual_owned)
            == {r.get('blockId') for r in rows if r['kind'] == 'owned'},
            'Replacement/extraction/probe/virtual identity sets differ')
    official_inputs = {}
    for entry in official_recipe['encodes']:
        path = contained(paths['officialRecipe'].parent, entry['path'])
        control = contained(paths['officialRecipe'].parent, entry['control']['source'])
        matched(path, entry['sha256']); matched(control, entry['control']['sha256'])
        b.verify_control(read_json(control), entry, official_recipe, SOURCE_SHA, gate_sha)
        official_inputs[entry['id']] = (path, entry)
        before[str(path)] = entry['sha256']; before[str(control)] = entry['control']['sha256']
    require(len(official_inputs) == 6, 'Complete six-source official base provenance required')
    header, pw, ph = b.dds_header(paths['baseDDS'])
    require((pw, ph) == (4096, 4016), 'Exact reviewed physical dimensions differ')
    choices = paths['baseChoices'].read_bytes()
    require(len(choices) == pw * ph // 16 and max(choices) < 6, 'Native base selection map differs')
    base = paths['baseDDS'].read_bytes()
    encodes = list(official_inputs.values())
    for number, (path, _) in enumerate(encodes):
        candidate_header, cw, ch = b.dds_header(path)
        b.match_layout(candidate_header, cw, ch, header, pw, ph)
        payload = path.read_bytes()[148:]
        for block_number, selection in enumerate(choices):
            if selection == number:
                offset = block_number * 16
                require(base[148 + offset:164 + offset] == payload[offset:offset + 16],
                        'Official base does not match six-source same-offset choice map')
        del payload
    np, Image = b.np, b.Image
    with Image.open(paths['sourceMask']) as image:
        mask = np.asarray(image.convert('RGBA'))
    with Image.open(paths['sourceColour']) as image:
        colour = np.asarray(image.convert('RGBA'))
    original, colour_alpha, top_pad, w, h = b.prepared_layout(mask, colour)
    require((w, h) == (pw, ph) and digest(original.tobytes()) == official_recipe['preparedPixelSHA256'],
            'Original padded pixels/layout differ')
    entries = b.frame_rows(paths['frames'], 4, mask.shape[1], mask.shape[0])
    require(len(entries) == 2500, 'Missing/unexpected original2500 frame context')
    offset_contract(rows, pw, ph, len(base))
    expected = b.decode(paths['baseDDS']).copy()
    provenance = []
    official_row = virtual['officialExistingContribution']
    for row in rows:
        bx, by = row['blockTopDown']['x'], row['blockTopDown']['y']
        rect = (slice(by * 4, by * 4 + 4), slice(bx * 4, bx * 4 + 4))
        offset, payload = row['nativeByteOffset'], bytes.fromhex(row['payloadHex'])
        require(digest(base[offset:offset + 16]) == row['oldPayloadSHA256'], 'Old base block differs')
        source_native, alpha_native = original[rect][::-1], colour_alpha[rect][::-1]
        require(digest(source_native.tobytes()) == row['sourceNativePixelSHA256']
                and digest(alpha_native.tobytes()) == row['pairedAlphaNativeSHA256'], 'Original source context differs')
        decoded = native_block(header, payload, Image, np)
        raw_max = int(abs(source_native.astype(np.int16) - decoded.astype(np.int16))[:, :, 3].max())
        require(raw_max <= 64, 'Replacement raw alpha exceeds unchanged64 bound')
        if row['kind'] == 'owned':
            block, fitted, selected = blocks[row['blockId']], probed[row['blockId']]['bestSSE'], virtual_owned[row['blockId']]
            check_source_pixels(row, block, original[rect], colour_alpha[rect], np)
            require(block['nativeDDSByteOffset'] == offset and selected['nativeDDSByteOffset'] == offset
                    and fitted['payloadSHA256'] == row['payloadSHA256'] and fitted['payload'] == row['payloadHex']
                    and selected['ownedCandidatePayloadSHA256'] == row['payloadSHA256'] and selected['virtuallyUsed'] is True,
                    'Owned payload/offset differs from exact reviewed selected evidence')
            require(np.array_equal(codec.decode(payload), decoded)
                    and np.array_equal(decoded, np.asarray(fitted['decodedNativeRGBA'], dtype=np.uint8)),
                    'Owned codec/source candidate differs from independent Pillow decode')
            require((fitted['mode'], fitted['rotation'], fitted['indexSelector'])
                    == (row['mode'], row['rotation'], row['indexSelector']), 'Owned configuration identity differs')
            old_score = score_native(source_native, expected[rect][::-1], alpha_native, np)
            new_score = score_native(source_native, decoded, alpha_native, np)
            require(new_score == fitted['weightedRGFloat32SSE'] == selected['newWeightedRGFloat32SSE']
                    and old_score == selected['oldWeightedRGFloat32SSE'] and new_score < old_score,
                    'Owned objective/provenance differs; native row ordering is mandatory')
        else:
            require(offset == official_row['nativeDDSByteOffset'] == 2774708
                    and row['payloadSHA256'] == official_row['candidatePayloadSHA256']
                    and row['officialId'] == official_row['encoderId']
                    and official_row['frozenTailEvidenceSHA256'] == PINS['tailEvidence'],
                    'Only the exact reviewed539 official contribution is allowed')
            path, encode = official_inputs[row['officialId']]
            with path.open('rb') as stream:
                stream.seek(offset)
                require(stream.read(16) == payload, 'Official contribution differs at native offset')
            require(encode['sha256'] == official_row['sourceDDSSHA256'], 'Official contributor hash differs')
        expected[rect] = decoded[::-1]
        provenance.append(dict(row, decodedNativePixelSHA256=digest(decoded.tobytes()), rawAlphaMax=raw_max))
    require(digest(expected.tobytes()) == virtual['virtualDecodedPixelSHA256'],
            'Expected decoded repair differs from reviewed virtual feasibility')
    for path, value in before.items():
        matched(path, value)
    require(b.dependency_inventory() == dependencies, 'Source/decoder dependencies changed during preflight')
    output_path(root, out, [Path(p) for p in before])
    return locals()


def read_json_line(line):
    require(bool(line.strip()), 'Empty/missing probe row')
    return json.loads(line)


def run(args):
    state = preflight(args)
    if args.validate_only:
        print(json.dumps({'schema': 'troop_dds_owned_mask_repair_preflight/1', 'passed': True,
                          'outputCreated': False, 'nativePayloadProof': False, 'replacements': 91}))
        return 0
    b, np, Image = state['b'], state['np'], state['Image']
    data = assemble(state['base'], state['rows'])
    out = output_path(state['root'], state['out'], [Path(p) for p in state['before']])
    out.mkdir(parents=True, exist_ok=False)
    target = out / 'repaired-mask.dds'
    target.write_bytes(data)
    b.dds_header(target)
    decoded = b.decode(target)
    require(np.array_equal(decoded, state['expected']), 'Assembled full DDS differs from independent selected pixels')
    mask, colour = state['mask'], state['colour']
    logical_h, logical_w = mask.shape[:2]
    final_mask = decoded[state['top_pad']:, :logical_w]
    ch, cw, hh = b.dds_header(state['paths']['colourDDS'])
    require((cw, hh) == (state['pw'], state['ph']), 'Fixed colour dimensions differ')
    colour_decoded = b.decode(state['paths']['colourDDS'])[state['top_pad']:, :logical_w]
    frames = []
    quality = state['quality']
    for number, entry in enumerate(state['entries']):
        x, y, w, h = (entry[k] for k in ('x', 'y', 'width', 'height'))
        top = logical_h - y - h
        rect = (slice(top, top + h), slice(x, x + w))
        row = quality.frame_report(colour[rect], colour_decoded[rect], mask[rect], final_mask[rect],
                                   palettes=number in (0, len(state['entries']) // 2, len(state['entries']) - 1))
        row.update({k: entry[k] for k in ('slot', 'alternate', 'page')})
        row['supplementalFailures'] = b.supplemental_failures(row)
        frames.append(row)
    raw = b.raw_alpha_metrics(mask, final_mask, quality)
    original_fail = sum(not row['passed'] for row in frames)
    supplement_fail = sum(bool(row['supplementalFailures']) for row in frames)
    frames_path = out / 'frames.jsonl'
    frames_path.write_text(''.join(json.dumps(row, separators=(',', ':')) + '\n' for row in frames), encoding='utf-8')
    patches_path = out / 'replacement-blocks.bin'
    patches_path.write_bytes(b''.join(bytes.fromhex(row['payloadHex']) for row in state['rows']))
    for path, value in state['before'].items():
        matched(path, value)
    after_deps = b.dependency_inventory()
    require(after_deps == state['dependencies'], 'Source/decoder dependencies changed during final proof')
    after = {path: sha(path) for path in state['before']}
    named = dict(state['named'])
    for i, (path, encode) in enumerate(state['official_inputs'].values()):
        named['officialDDS' + str(i)] = {'source': path.relative_to(state['root']).as_posix(),
                                      'sha256': encode['sha256'], 'container': 'raw'}
        control = contained(state['paths']['officialRecipe'].parent, encode['control']['source'])
        named['officialControl' + str(i)] = {'source': control.relative_to(state['root']).as_posix(),
                                          'sha256': encode['control']['sha256'], 'container': 'raw'}
    receipt = {
        'schema': 'troop_dds_owned_block_repair_proof/1', 'sourceCommit': args.source_commit,
        'DIAGNOSTIC_ONLY': False, 'nativePayloadProof': True, 'role': 'mask',
        'source': {'path': SOURCE, 'sha256': SOURCE_SHA, 'pixelSHA256': digest(mask.tobytes()),
                   'logicalWidth': logical_w, 'logicalHeight': logical_h},
        'pairedColour': {'path': SOURCE.replace('_m.png', '.png'), 'sha256': COLOUR_SHA,
                         'alphaSHA256': digest(colour[:, :, 3].tobytes())},
        'dimensions': {'physicalWidth': state['pw'], 'physicalHeight': state['ph']},
        'baseKind': 'official-selected',
        'base': {'path': state['named']['baseDDS']['source'], 'sha256': PINS['baseDDS'],
                 'proofSHA256': PINS['baseProof'], 'headerSHA256': digest(state['header'])},
        'codec': {'source': 'block_codec.py', 'sha256': sha(state['source_paths']['block_codec.py']),
                  'originalFrozenSHA256': ORIGINAL_CODEC_SHA, 'producer': 'owned Python+NumPy Mode4/5'},
        'sourceBindings': state['recipe']['sourceBindings'],
        'producerSHA256': sha(state['source_paths']['block_repair.py']),
        'codecSHA256': sha(state['source_paths']['block_codec.py']),
        'selectorSHA256': SELECTOR_SHA, 'frozenQualitySHA256': b.QUALITY_SHA,
        'recipeSHA256': sha(state['recipe_path']), 'namedInputs': named,
        'bindingsBefore': state['before'], 'bindingsAfter': after, 'inputBindingsUnchanged': True,
        'sourceInputsBeforeAfterStable': True,
        'dependenciesBefore': state['dependencies'], 'dependenciesAfter': after_deps,
        'replacements': state['provenance'],
        'replacementPayload': {'source': patches_path.name, 'sha256': sha(patches_path), 'length': patches_path.stat().st_size},
        'candidate': {'source': target.name, 'sha256': sha(target), 'decodedPixelSHA256': digest(decoded.tobytes()),
                      'headerUnchanged': True, 'unlistedBlocksUnchanged': True, 'changedSetExactlyListed': True},
        'gateSettings': state['gate_settings'], 'gateSettingsSHA256': state['gate_sha'],
        'gates': {'frameCount': len(frames), 'originalFailures': original_fail,
                  'supplementFailures': supplement_fail, 'maskRawAlpha': raw,
                  'maskRawAlphaPassed': b.alpha_metrics_pass(raw)},
        'frameReport': {'source': frames_path.name, 'sha256': sha(frames_path)},
        'passed': not original_fail and not supplement_fail and b.alpha_metrics_pass(raw),
        'limits': 'Exact single captured page only; software native DDS payload/decode proof. No GPU/shader/live acceptance or corpus generalization.'}
    b.write_json(out / 'receipt.json', receipt)
    print(json.dumps({k: receipt[k] for k in ('passed', 'candidate', 'gates')}, indent=2))
    return 0 if receipt['passed'] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--recipe', type=Path, required=True)
    parser.add_argument('--selector-source', type=Path, required=True)
    parser.add_argument('--quality-source', type=Path, required=True)
    parser.add_argument('--source-commit', required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--validate-only', action='store_true')
    return run(parser.parse_args())


if __name__ == '__main__':
    raise SystemExit(main())
