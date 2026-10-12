"""Bounded offline format, orientation and frame-loss guard controls."""
import argparse
import json
from pathlib import Path
import struct
import tempfile
import shutil
import hashlib
import copy

import numpy as np
from PIL import Image

import pipeline
from quality import frame_report, paired_alpha_report


def run_checks():
    checks = 0
    def check(condition, message):
        nonlocal checks
        if not condition:
            raise AssertionError(message)
        checks += 1
    a = np.zeros((12, 12, 4), dtype=np.uint8)
    a[1:5, 1:4] = [250, 30, 10, 255]
    a[7:11, 7:11] = [10, 30, 250, 255]
    a[5, 10] = [240, 220, 20, 255]  # tiny one-pixel design
    m = np.zeros_like(a)
    m[:, :, 3] = a[:, :, 3]
    m[1:5, 1:4, 0] = 255
    check(frame_report(a, a, m, m, palettes=True)['passed'], 'Exact asymmetric image passes')
    check(not frame_report(a, np.flip(a, axis=0), m, m)['passed'], 'Wrong vertical orientation refuses')
    check(not frame_report(a, np.flip(a, axis=1), m, m)['passed'], 'Wrong horizontal orientation refuses')
    damaged = a.copy()
    damaged[5, 10] = 0
    check(not frame_report(a, damaged)['passed'], 'Tiny opaque design erasure refuses')
    halo = a.copy()
    halo[6, 10] = [255, 255, 255, 200]
    check(not frame_report(a, halo)['passed'], 'New transparent-region alpha halo refuses')
    wrong_mask = m.copy()
    wrong_mask[:, :, 0] = 255 - wrong_mask[:, :, 0]
    check(not frame_report(a, a, m, wrong_mask)['passed'], 'Team-red mask semantic drift refuses')
    wrong_mask[:, :, 1] = 255
    check(not frame_report(a, a, m, wrong_mask)['passed'], 'Chop-green mask drift refuses')
    check(paired_alpha_report(a, a, a, a)['passed'], 'Exact companion alpha passes')
    check(not paired_alpha_report(a, a, a, damaged)['passed'], 'Independent companion alpha erasure refuses')
    with tempfile.TemporaryDirectory(prefix='troop-dds-controls-') as scratch:
        root = Path(scratch)
        table = root / 'frames.tsv'
        table.write_text(pipeline.HEADER + '\n0\t0\t0\t1\t2\t4\t5\t0.5\t0.25\t64\n', encoding='utf-8')
        check(len(pipeline.validate_frames(table, {0: (7, 9)})) == 1, 'Logical bottom-left frame inside unchanged page')
        try:
            pipeline.validate_frames(table, {0: (4, 9)})
            raise AssertionError('Frame outside original logical image accepted')
        except ValueError:
            checks += 1
        # Synthetic DDS raw header is never uploaded or treated as a real decode.
        header = bytearray(148)
        header[:4] = b'DDS '
        struct.pack_into('<IIII', header, 4, 124, 0x81007, 12, 8)
        struct.pack_into('<I', header, 28, 1)
        struct.pack_into('<II', header, 76, 32, 4)
        header[84:88] = b'DX10'
        struct.pack_into('<IIIII', header, 128, 98, 3, 0, 1, 0)
        dds = root / 'fixture.dds'
        dds.write_bytes(header + bytes(2 * 3 * 16))
        check(pipeline.dds_info(dds)['payloadBytes'] == 96, 'Exact BC7 payload parsed')
        for mutation in ('truncated', 'array', 'srgb', 'mips', 'legacy', 'custom-alpha', 'premultiplied-alpha'):
            damaged_header = bytearray(header)
            if mutation == 'array':
                struct.pack_into('<I', damaged_header, 140, 2)
            elif mutation == 'srgb':
                struct.pack_into('<I', damaged_header, 128, 99)
            elif mutation == 'mips':
                struct.pack_into('<I', damaged_header, 28, 2)
            elif mutation == 'legacy':
                damaged_header[84:88] = b'DXT5'
            elif mutation == 'custom-alpha':
                struct.pack_into('<I', damaged_header, 144, 4)
            elif mutation == 'premultiplied-alpha':
                struct.pack_into('<I', damaged_header, 144, 2)
            dds.write_bytes(damaged_header + bytes(95 if mutation == 'truncated' else 96))
            try:
                pipeline.dds_info(dds)
                raise AssertionError('Unsafe DDS contract accepted')
            except ValueError:
                checks += 1
        # Transparent TOP+RIGHT storage padding preserves every original pixel
        # in the bottom-left logical crop, without a size/filter operation.
        original = Image.fromarray(a[:9, :7])
        padded = Image.new('RGBA', (8, 12))
        padded.paste(original, (0, 3))
        check(np.array_equal(np.asarray(padded)[3:, :7], np.asarray(original)), 'Logical pixel registration retained')
        check(not np.asarray(padded)[:3].any() and not np.asarray(padded)[:, 7:].any(), 'Only transparent top/right added')
        # Finalize reuses only exact existing bytes. Synthetic header data tests
        # this preflight; full fidelity is separately exercised by real codecs.
        source, output = root / 'source', root / 'output'
        source.mkdir(); (output / 'art').mkdir(parents=True)
        Image.new('RGBA', (8, 12)).save(source / 'page0.png')
        (source / 'note.txt').write_text('protected')
        (output / 'art/note.txt').write_text('protected')
        (output / 'art/page0.dds').write_bytes(header + bytes(96))
        row = {'source': 'page0.png', 'target': 'page0.dds', 'role': 'colour',
               'oldSHA256': pipeline.sha(source / 'page0.png'),
               'newSHA256': pipeline.sha(output / 'art/page0.dds'),
               'logicalWidth': 8, 'logicalHeight': 12, 'width': 8, 'height': 12,
               'format': 'BC7_UNORM', 'dds': pipeline.dds_info(output / 'art/page0.dds')}
        records = {'page0.png': row['oldSHA256'], 'note.txt': pipeline.sha(source / 'note.txt')}
        rows = [dict(row, width=8, height=12)]
        scope, pin = {'metadata': {}}, {'sha256': 'control-only-pin'}
        partial = {'schema': 'troop_dds_conversion/1', 'complete': False, 'files': [row],
                   'encoder': pin, 'designScope': scope, 'encoderEnvironment': {}}
        def attempt(plan):
            pipeline.write_json(output / 'mapping-partial.json', plan)
            return pipeline.finalize(source, output, None, 'gpu', 32, records, pin, rows, scope, {})
        # A guarded positive path stops at an explicit sentinel, without
        # claiming synthetic DDS payloads passed a decoder/fidelity comparison.
        original_regen, original_finish = pipeline.regenerate_metadata, pipeline.finish
        pipeline.regenerate_metadata = lambda *args: ([], {})
        pipeline.finish = lambda *args: 'PRECHECK_ONLY'
        try:
            check(attempt(copy.deepcopy(partial)) == 'PRECHECK_ONLY', 'Exact partial source/output preflight passes')
            for mutation in ('old-source', 'candidate-hash', 'scope', 'extra-file', 'non-art', 'complete'):
                changed = copy.deepcopy(partial)
                if mutation == 'old-source': changed['files'][0]['oldSHA256'] = '0' * 64
                elif mutation == 'candidate-hash': changed['files'][0]['newSHA256'] = '0' * 64
                elif mutation == 'scope': changed['designScope'] = {'metadata': {'foreign': '0' * 64}}
                elif mutation == 'extra-file': (output / 'art/foreign.dds').write_bytes(b'foreign')
                elif mutation == 'non-art': (output / 'art/note.txt').write_text('changed')
                elif mutation == 'complete': (output / 'mapping.json').write_text('{}')
                try:
                    attempt(changed)
                    raise AssertionError('Finalize accepted ' + mutation)
                except ValueError:
                    checks += 1
                if mutation == 'extra-file': (output / 'art/foreign.dds').unlink()
                elif mutation == 'non-art': (output / 'art/note.txt').write_text('protected')
                elif mutation == 'complete': (output / 'mapping.json').unlink()
        finally:
            pipeline.regenerate_metadata, pipeline.finish = original_regen, original_finish
    failures = [{'passed': False, 'failures': ['mask:redTeamTint']}]
    check(pipeline.mask_exception_allowed(failures, 'BC3_UNORM'), 'Failed uniform BC3 mask may enter BC7 control')
    check(not pipeline.mask_exception_allowed(failures, 'BC7_UNORM'), 'Failed BC7 cannot retry or relax gate')
    check(not pipeline.mask_exception_allowed([{'passed': False, 'failures': ['alphaMax']}], 'BC3_UNORM'), 'Colour alpha failure cannot enter mask exception')
    check(not pipeline.mask_exception_allowed([{'passed': True, 'failures': []}], 'BC3_UNORM'), 'Passing BC3 cannot change codec')
    return checks


def encoder_controls(encoder, out):
    """Actual pinned codec controls, entirely within a fresh private directory."""
    pin = pipeline.read_json(Path(__file__).with_name('encoder-pin.json'))
    if pipeline.sha(encoder) != pin['sha256']:
        raise ValueError('Unverified encoder control tool')
    out.mkdir(parents=True, exist_ok=False)
    source, candidate = out / 'source', out / 'art'
    source.mkdir(); candidate.mkdir()
    pixels = np.zeros((9, 13, 4), dtype=np.uint8)
    pixels[:, :, :] = [40, 100, 140, 255]
    pixels[:4, :4] = [230, 20, 30, 255]
    pixels[-4:, -4:] = [20, 40, 230, 255]
    pixels[:4, -4:] = [230, 210, 10, 255]
    pixels[-4:, :4] = [20, 230, 40, 255]
    Image.fromarray(pixels).save(source / 'page0.png')
    mask_pixels = np.zeros_like(pixels)
    mask_pixels[:, :, 0] = 255
    mask_pixels[:, :, 3] = 255
    Image.fromarray(mask_pixels).save(source / 'page0_m.png')
    row = {'source': 'page0.png', 'oldSHA256': pipeline.sha(source / 'page0.png'),
           'width': 13, 'height': 9, 'role': 'colour'}
    colour = pipeline.convert_one(source, out / 'first', encoder, row, 'gpu')
    repeat = pipeline.convert_one(source, out / 'repeat', encoder, row, 'gpu')
    shutil.copy2(out / 'first/encoder/page0.dds', candidate / 'page0.dds')
    decoded = pipeline.logical_pixels(candidate / 'page0.dds', colour)
    orientation = frame_report(pixels, decoded, palettes=False)
    if not orientation['passed'] or colour['newSHA256'] != repeat['newSHA256']:
        raise AssertionError('Encoded asymmetric orientation/padding or local determinism failed')
    # Deliberately mismatched BC3 data proves the exception requires a RED
    # source-bound control, then actual BC7 encoding must pass the same bounds.
    wrong = np.zeros_like(mask_pixels); wrong[:, :, 3] = 255
    Image.fromarray(wrong).save(source / 'wrong_m.png')
    wrong_row = {'source': 'wrong_m.png', 'oldSHA256': pipeline.sha(source / 'wrong_m.png'),
                 'width': 13, 'height': 9, 'role': 'mask'}
    mask = pipeline.convert_one(source, out / 'wrong', encoder, wrong_row, 'gpu')
    mask.update(source='page0_m.png', target='page0_m.dds', oldSHA256=pipeline.sha(source / 'page0_m.png'),
                format='BC3_UNORM')
    # Opaque controls normally choose BC1. The exception's intentional RED
    # control uses a real BC3-encoded wrong page, not a relabeled BC1 payload.
    generated, timing = pipeline.run_encoder(encoder, out / 'wrong/padded-input/wrong_m.png',
                out / 'wrong-bc3', 'BC3_UNORM', 'gpu', 32)
    mask.update(newSHA256=pipeline.sha(generated), encoderTiming=timing)
    shutil.copy2(generated, candidate / 'page0_m.dds')
    entries = [{'x': 0, 'y': 0, 'width': 13, 'height': 9, 'slot': 0, 'alternate': 0}]
    reports = pipeline.gated_page(source, candidate, colour, mask, entries, out, encoder, 'gpu', 32)
    exception = mask['codecException']
    failed = pipeline.read_json(out / exception['failedControl']['source'])
    passed = pipeline.read_json(out / exception['successfulControl']['source'])
    valid = (not failed['passed'] and passed['passed'] and mask['format'] == 'BC7_UNORM'
             and failed['sourceSHA256'] == passed['sourceSHA256'] == mask['oldSHA256']
             and failed['gateSettingsSHA256'] == passed['gateSettingsSHA256'] == pipeline.GATE_SHA
             and all(r['passed'] for r in reports))
    if not valid:
        raise AssertionError('Actual codec exception source/gate binding failed')
    repair_root = out / 'repair-control'
    (repair_root / 'source').mkdir(parents=True)
    (repair_root / 'art').mkdir()
    aliases = []
    for name in ('page0', 'alias'):
        shutil.copy2(source / 'page0.png', repair_root / 'source' / (name + '.png'))
        shutil.copy2(candidate / 'page0.dds', repair_root / 'art' / (name + '.dds'))
        aliases.append(dict(colour, source=name + '.png', target=name + '.dds'))
    partial = {'schema': 'troop_dds_conversion/1', 'complete': False, 'files': aliases,
               'encoder': pin, 'designScope': {'metadata': {}}, 'encoderEnvironment': {}}
    pipeline.write_json(repair_root / 'mapping-partial.json', partial)
    rows = [dict(r, width=r['logicalWidth'], height=r['logicalHeight']) for r in aliases]
    records = {r['source']: r['oldSHA256'] for r in aliases}
    original_regen, original_finish = pipeline.regenerate_metadata, pipeline.finish
    pipeline.regenerate_metadata = lambda *args: ([], {})
    pipeline.finish = lambda *args: args[7]
    try:
        repaired = pipeline.finalize(repair_root / 'source', repair_root, encoder, 'gpu', 32,
                          records, pin, rows, {'metadata': {}}, {}, repair_page='page0.png')
    finally:
        pipeline.regenerate_metadata, pipeline.finish = original_regen, original_finish
    repair_passed = (len(repaired) == 2 and len({r['newSHA256'] for r in repaired}) == 1
                    and all(r['repairControl']['requestedSource'] == 'page0.png' for r in repaired)
                    and all(pipeline.sha(repair_root / 'art' / r['target']) == r['newSHA256'] for r in repaired))
    if not repair_passed:
        raise AssertionError('Explicit one-source repair failed to bind exact-byte aliases')
    result = {'schema': 'troop_dds_encoded_controls/1', 'passed': True,
              'asymmetricOrientationAndPaddingPassed': orientation['passed'],
              'localByteRepeatPassed': colour['newSHA256'] == repeat['newSHA256'],
              'failedBc3PassingBc7SameSourceSameGate': valid, 'encoderSha256': pin['sha256'],
              'exactIdentityAliasRepairPassed': repair_passed,
              'nativeGameExecuted': False, 'actualShaderExecuted': False}
    pipeline.write_json(out / 'report.json', result)
    print('PASS: actual asymmetric codec/padding, byte repeat, RED BC3/GREEN BC7 source-bound controls')


def captured_metadata_controls(source, index, baseline_sha, out):
    """Real captured metadata, synthetic DDS identities; no codec acceptance."""
    source = source.resolve()
    records = pipeline.baseline_records(source.resolve(), index.resolve(), baseline_sha)
    rows = pipeline.discover(source)
    scope = pipeline.design_scope(source, rows, records)
    mapping = [dict(r, target=Path(r['source']).with_suffix('.dds').as_posix(),
        logicalWidth=r['width'], logicalHeight=r['height'],
        width=(r['width'] + 3) // 4 * 4, height=(r['height'] + 3) // 4 * 4,
        newSHA256=hashlib.sha256(('CONTROL-ONLY-' + r['oldSHA256']).encode()).hexdigest()) for r in rows]
    out.mkdir(parents=True, exist_ok=False)
    (out / 'art/BepInEx/plugins/ByzantineTeamHeraldry').mkdir(parents=True)
    metadata, frames = pipeline.regenerate_metadata(source, out / 'art', mapping, scope)
    identities = pipeline.registry_identity_gate(source, out / 'art', mapping)
    pairs_path = out / 'art/BepInEx/plugins/ByzantineTeamHeraldry/pairs.tsv'
    pairs_text = pairs_path.read_text()
    pair_lines = pairs_text.splitlines()
    first, second = pair_lines[0].split('\t'), pair_lines[1].split('\t')
    second[0], second[2] = first[0], '0' * 64
    pair_lines[1] = '\t'.join(second)
    pairs_path.write_text('\n'.join(pair_lines) + '\n')
    try:
        pipeline.registry_identity_gate(source, out / 'art', mapping)
        raise AssertionError('Conflicting collapsed companion identities accepted')
    except ValueError:
        pass
    pairs_path.write_text(pairs_text)
    rules_path = out / 'art/BepInEx/plugins/ByzantineTeamHeraldry/standing-rules.tsv'
    rules_text = rules_path.read_text()
    rule_lines = rules_text.splitlines()
    fields = rule_lines[0].split('\t'); fields[5] = 'units/foreign/context'
    rule_lines[0] = '\t'.join(fields)
    rules_path.write_text('\n'.join(rule_lines) + '\n')
    try:
        pipeline.registry_identity_gate(source, out / 'art', mapping)
        raise AssertionError('Changed standing context accepted')
    except ValueError:
        pass
    rules_path.write_text(rules_text)
    # Every inventory non-art line is byte-preserved, while both the PNG entry
    # and corresponding manifest hashes follow the controlled new identities.
    for row in metadata:
        if row['kind'] != 'hash-inventory':
            continue
        original = (source / row['source']).read_text().splitlines()
        changed = (out / 'art' / row['source']).read_text().splitlines()
        if len(original) != len(changed):
            raise AssertionError('Inventory row count changed')
        for before, after in zip(original, changed):
            name = before.split('\t')[1]
            if not name.endswith('.png') and not name.endswith('manifest.json') and before != after:
                raise AssertionError('Non-art inventory entry changed')
    mutated = [dict(r) for r in rows]
    mutated[0]['oldSHA256'] = '0' * 64
    try:
        pipeline.design_scope(source, mutated, records)
        raise AssertionError('Foreign source identity accepted')
    except ValueError:
        pass
    result = {'schema': 'troop_dds_captured_metadata_controls/1', 'passed': True,
              'atlasSources': len(rows), 'changedMetadataPaths': len(metadata),
              'frameBanks': len(frames), 'frameCount': sum(len(v) for v in frames.values()),
              'exactCommittedSourceAndMetadataScope': True, 'mutatedSourceRejected': True,
              'nonArtInventoryLinesPreserved': True,
              'registryDuplicateAndExactContextGate': identities['passed'],
              'conflictingIdentityCollapseRejected': True, 'mutatedStandingContextRejected': True,
              'scope': 'Actual captured frame rectangles and metadata; synthetic DDS hashes only, no encoded corpus or native acceptance'}
    pipeline.write_json(out / 'report.json', result)
    print('PASS:', len(rows), 'exact sources;', len(metadata), 'metadata paths;', result['frameCount'], 'original frame bounds')


def calibration(source, colour, mask, out):
    bank = source / 'BepInEx/plugins/ByzantineUnits/units/Cataphract/body_knight'
    manifest = pipeline.read_json(bank / 'manifest.json')
    frames = pipeline.validate_frames(bank / 'frames.tsv',
                {i: (p['width'], p['height']) for i, p in enumerate(manifest['pages'])})
    a = np.asarray(Image.open(bank / 'page0.png').convert('RGBA'))
    m = np.asarray(Image.open(bank / 'page0_m.png').convert('RGBA'))
    b, n = pipeline.decode_dds_top_down(colour), pipeline.decode_dds_top_down(mask)
    reports = []
    for entry in frames:
        if entry['page'] != 0:
            continue
        x, y, w, h = [entry[key] for key in ('x', 'y', 'width', 'height')]
        top = a.shape[0] - y - h
        rect = (slice(top, top + h), slice(x, x + w))
        result = frame_report(a[rect], b[rect], m[rect], n[rect], palettes=len(reports) < 8)
        result.update(slot=entry['slot'], alternate=entry['alternate'])
        reports.append(result)
    summary = {'frameCount': len(reports), 'failed': sum(not r['passed'] for r in reports), 'frames': reports}
    pipeline.write_json(out, summary)
    print('CALIBRATION:', summary['frameCount'], 'actual frames;', summary['failed'], 'fidelity failures')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source')
    parser.add_argument('--colour')
    parser.add_argument('--mask')
    parser.add_argument('--out')
    parser.add_argument('--encoder')
    parser.add_argument('--encoder-out')
    parser.add_argument('--baseline-art')
    parser.add_argument('--baseline-index')
    parser.add_argument('--baseline-sha')
    parser.add_argument('--metadata-out')
    args = parser.parse_args()
    print('PASS:', run_checks(), 'bounded format/orientation/frame-loss controls; native game not executed')
    if args.encoder:
        if not args.encoder_out:
            parser.error('Actual codec controls require --encoder-out')
        encoder_controls(Path(args.encoder), Path(args.encoder_out))
    if args.baseline_art:
        if not all((args.baseline_index, args.baseline_sha, args.metadata_out)):
            parser.error('Captured metadata checks require --baseline-index --baseline-sha --metadata-out')
        captured_metadata_controls(Path(args.baseline_art), Path(args.baseline_index), args.baseline_sha, Path(args.metadata_out))
    if args.source:
        if not all((args.colour, args.mask, args.out)):
            parser.error('Calibration requires --colour --mask --out')
        calibration(Path(args.source), Path(args.colour), Path(args.mask), Path(args.out))
