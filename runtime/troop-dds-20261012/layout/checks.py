"""Focused private source fixture; reads only frozen JSON/TSV, never DDS payloads."""
import argparse
from copy import deepcopy
import csv
import io
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_layout_index import PreviewIndexSource, generate, legacy_module, asset_qualification
from source_binding import SourceCommitBinding, SOURCES, EXTRA_SOURCES, AREA
from layout_overlay import (BANK, BASE_SHA, COLUMNS, COUNTS, ContractError, LITERALS,
                            LayoutSuccessor, LoadedOverlay, PinnedDocument, canonical, digest)


def refused(action, reason):
    try:
        action()
    except ContractError as error:
        assert reason in str(error), (reason, str(error))
    else:
        raise AssertionError('Expected refusal: ' + reason)


def table(rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=COLUMNS, delimiter='\t', lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode('utf8')


def run(root, overlay_path, overlay_sha, out, source_commit):
    out.mkdir(exist_ok=False)
    pin = PinnedDocument(overlay_path.relative_to(root).as_posix(), overlay_path.stat().st_size, overlay_sha)
    loaded = LoadedOverlay.read(root, pin)
    legacy = legacy_module(Path(__file__).resolve().parents[3])
    old_rows = legacy.trusted_preview_registrations(loaded.base)
    admitted = loaded.admit(old_rows)
    groups = []

    def group(name, action):
        action()
        groups.append(dict(name=name, passed=True))
        print('PASS ' + name)

    def admit(overlay=None, base=None, proof=None):
        return LayoutSuccessor.admit(overlay or loaded.overlay, base or loaded.base,
                                     proof or loaded.proof, loaded.metadata, old_rows)

    def exact_counts_and_membership():
        assert admitted.summary()['counts'] == COUNTS
        removed = {BANK + 'page0.dds', BANK + 'page0_m.dds'}
        assert list(admitted.unchanged_files) == [p for p in loaded.base['files'] if p['target'] not in removed]
        assert list(admitted.unchanged_metadata) == [p for p in loaded.base['metadata'] if p['target'] != BANK + 'manifest.json']
        assert list(admitted.unchanged_preserved) == [(p, sha) for p, sha in loaded.base['preserved'].items()
                                                   if p != BANK + 'frames.tsv']
        assert len(admitted.unchanged_files) + len(admitted.replacement.added) == 989
        assert len(admitted.unchanged_metadata) + 2 == 169
        assert len(admitted.unchanged_preserved) == 329
    group('exact989_330_165_169_329_and_complete_unchanged_rows', exact_counts_and_membership)

    def expected_rows():
        from pathlib import PureWindowsPath
        old = [r for r in old_rows if not r[0].startswith('units/BorderRider/body_horse_archer_top/')]
        new = []
        for p in loaded.proof['files']:
            name = PureWindowsPath(p['path']).name
            if name.endswith('.dds'):
                new.append(('units/BorderRider/body_horse_archer_top/' + name,
                            'mask' if name.endswith('_m.dds') else 'colour', p['sha256'], 2048, 2048))
        assert tuple(sorted(old + new)) == admitted.registrations and len(old) == 322 and len(new) == 8
        text = PreviewIndexSource.bytes(admitted.registrations, private=True).decode('utf8')
        parsed = [tuple(json.loads(line.strip().rstrip(',')).split('\t')) for line in text.splitlines()
                  if line.strip().startswith('"units/')]
        expected = [tuple(map(str, r)) for r in admitted.registrations]
        assert parsed == expected and 'Source-bound one-bank layout candidate' in text and len(parsed) == 330
    group('independent_old322_plus_proof8_exact_emitted_rows', expected_rows)

    def legacy_unchanged():
        assert len(old_rows) == 324
        path = out / 'legacy.g.cs'
        legacy.generate_preview_trusted_index(loaded.base, path)
        assert path.read_bytes() == PreviewIndexSource.bytes(old_rows)
        try:
            legacy.trusted_preview_registrations(loaded.overlay)
        except ValueError as error:
            assert 'Complete accepted DDS contract required' in str(error)
        else:
            raise AssertionError('Legacy unexpectedly accepted successor schema')
    group('legacy324_162_and_emitter_byte_compatibility_and_successor_refusal', legacy_unchanged)

    def schemas():
        for key, value in [('schema', 'troop_dds_conversion/1'), ('deployable', True), ('state', 'ACCEPTED')]:
            x = deepcopy(loaded.overlay); x[key] = value
            refused(lambda: admit(x), 'Private exact successor schema')
        for key in ('unchangedFrameTables', 'files', 'metadata', 'preserved'):
            x = deepcopy(loaded.overlay); x[key] = True
            refused(lambda: admit(x), 'Unexpected contract fields')
        x = deepcopy(loaded.overlay); x['expectedDerivedCounts']['metadata'] = 168
        refused(lambda: admit(x), 'accounting')
    group('schema_deployable_false_and_no_extra_mutation_or_false_preservation_claim', schemas)

    def source_preimages():
        x = deepcopy(loaded.overlay); x['bank'] = BANK.replace('BorderRider', 'Hoplite')
        refused(lambda: admit(x), 'Wrong bank')
        x = deepcopy(loaded.overlay); x['sourcePins'][2]['sha256'] = loaded.base['files'][0]['oldSHA256']
        refused(lambda: admit(x), 'Four exact source preimages')
        x = deepcopy(loaded.overlay); x['removePages'].reverse()
        refused(lambda: admit(x), 'Named removed pair')
        x = deepcopy(loaded.overlay); x['manifestReplacement']['before']['sha256'] = 'f1269312c440edc4bef17e5af74feb5339d5c6cf4dc864c1400a8978ebaa702a'
        refused(lambda: admit(x), 'Metadata preimage/output')
    group('exact_bank_source_dds_and_current_manifest_preimages_not_png_era', source_preimages)

    def page_headers():
        mutations = dict(bytes=4194453, role='mask', width=4096, height=1024, format='BC7_UNORM_SRGB',
                         headerBytes=128, payloadBytes=1, mipLevels=2, alphaMode=3)
        for key, value in mutations.items():
            x = deepcopy(loaded.overlay); x['addPages'][0][key] = value
            refused(lambda: admit(x), 'role/header/length')
        x = deepcopy(loaded.overlay); x['addPages'][0]['width'] = True
        refused(lambda: admit(x), 'role/header/length')
    group('admitted_bc7_dx10_single_mip_unorm_alpha_length_exactness', page_headers)

    def paired_paths():
        for name in ('page4.dds', '../page0.dds', 'Page0.dds', 'page0.png'):
            x = deepcopy(loaded.overlay); x['addPages'][0]['target'] = BANK + name
            refused(lambda: admit(x), 'relative path' if '..' in name else 'page range')
        for values in (loaded.overlay['addPages'][:-1], loaded.overlay['addPages'] + loaded.overlay['addPages'][:1]):
            x = deepcopy(loaded.overlay); x['addPages'] = deepcopy(values)
            refused(lambda: admit(x), 'Exact eight')
        x = deepcopy(loaded.overlay); x['addPages'][0]['sha256'] = '0' * 64
        refused(lambda: admit(x), 'Exact eight')
    group('paired_membership_contiguous_paths_no_alias_traversal_or_unproved_hash', paired_paths)

    def proof_obligations():
        for field in ('passed', 'twoPixelClampCoordinateProof', 'completeSourceShaVerified', 'originalSourcesUnchanged',
                      'pointClampSingleMipRequired', 'linearFalseUnchanged'):
            p = deepcopy(loaded.proof); p[field] = False
            refused(lambda: admit(proof=p), 'transport' if field == 'passed' else 'obligation')
        for field, value in [('frames', 1295), ('normal', 1167), ('pagePairs', 3), ('shaderUVOrGPUProof', True)]:
            p = deepcopy(loaded.proof); p[field] = value
            refused(lambda: admit(proof=p), 'scope or frame semantics')
    group('transport_proof_semantics_not_a_shader_or_deployment_claim', proof_obligations)

    def manifest_changes():
        for key, value, reason in [('spriteScale', 2.0, 'Unrelated manifest'), ('framesSha256', '0' * 64, 'Manifest frame pin')]:
            x = json.loads(loaded.metadata[2]); x[key] = value
            refused(lambda: admitted.replacement.validate_manifest(loaded.metadata[0], canonical(x)), reason)
        x = json.loads(loaded.metadata[2]); x['pages'][1]['maskSha256'] = x['pages'][0]['maskSha256']
        refused(lambda: admitted.replacement.validate_manifest(loaded.metadata[0], canonical(x)), 'Manifest pages')
    group('actual_manifest_semantic_gate_rejects_unrelated_changes_and_swapped_pairs', manifest_changes)

    original = list(csv.DictReader(io.StringIO(loaded.metadata[1].decode('utf8')), delimiter='\t'))
    moved = list(csv.DictReader(io.StringIO(loaded.metadata[3].decode('utf8')), delimiter='\t'))

    def literal_frames():
        assert len(original) == len(moved) == 1296
        assert sum(r['alt'] == '0' for r in moved) == 1168
        assert all(tuple(a[k] for k in LITERALS) == tuple(b[k] for k in LITERALS) for a, b in zip(original, moved))
        for field in LITERALS:
            rows = deepcopy(moved); rows[0][field] += '0'
            refused(lambda: admitted.replacement.validate_frames(loaded.metadata[1], table(rows)), 'Literal frame')
    group('all1296_literal_frame_fields_and_each_forbidden_delta', literal_frames)

    def frame_geometry():
        for field, value, reason in [('page', '4', 'Frame page'), ('x', '-1', 'bounds'), ('y', '2048', 'bounds'),
                                     ('x', str(int(moved[0]['x']) + 1), 'texel phase')]:
            rows = deepcopy(moved); rows[0][field] = value
            refused(lambda: admitted.replacement.validate_frames(loaded.metadata[1], table(rows)), reason)
        old, new = deepcopy(original), deepcopy(moved)
        old[1]['slot'], old[1]['alt'] = old[0]['slot'], old[0]['alt']
        new[1]['slot'], new[1]['alt'] = new[0]['slot'], new[0]['alt']
        refused(lambda: admitted.replacement.validate_frames(table(old), table(new)), 'Duplicate/invalid')
        refused(lambda: admitted.replacement.validate_frames(loaded.metadata[1], table(moved[:-1])), 'row shape/count')
    group('actual_frame_gate_bounds_native_phase_duplicates_count', frame_geometry)

    def pinned_reader():
        base_raw = (root / loaded.overlay['base']['path']).read_bytes()
        changes = [('base-dds', next(p['newSHA256'] for p in loaded.base['files'] if not p['target'].startswith(BANK))),
                   ('base-metadata', next(p['newSHA256'] for p in loaded.base['metadata'] if not p['target'].startswith(BANK))),
                   ('base-preserved', next(sha for p, sha in loaded.base['preserved'].items() if not p.startswith(BANK)))]
        for name, original_sha in changes:
            # Change exactly one hash occurrence in the actual base bytes; retain all JSON layout and counts.
            bad_raw = base_raw.replace(original_sha.encode('ascii'), b'0' * 64, 1)
            assert len(bad_raw) == len(base_raw) and bad_raw != base_raw
            path = out / (name + '-mutated.json'); path.write_bytes(bad_raw)
            bp = PinnedDocument(path.relative_to(root).as_posix(), path.stat().st_size, BASE_SHA)
            refused(lambda: bp.read(root, 8 * 1024 * 1024), 'bytes differ')
        bad = deepcopy(loaded.proof); bad['transportProof'][0]['copiedBlocks'] -= 1
        path = out / 'proof-mutated.json'; path.write_bytes(canonical(bad))
        wanted = loaded.overlay['evidence']['transport']['sha256']
        bp = PinnedDocument(path.relative_to(root).as_posix(), path.stat().st_size, wanted)
        refused(lambda: bp.read(root, 8 * 1024 * 1024), 'bytes differ')
        for value in ('../outside.json', 'C:/outside.json', 'a\\b.json'):
            refused(lambda: PinnedDocument.admit(dict(path=value, bytes=1, sha256='0' * 64)), 'relative path')
        refused(lambda: pin.read(root, 1), 'exceeds cap')
    group('whole_base_and_proof_byte_pins_prevent_unselected_mutation_and_paths_are_bounded', pinned_reader)

    def metadata_preimages():
        values = list(loaded.metadata); values[3] += b'\n'
        refused(lambda: LayoutSuccessor.admit(loaded.overlay, loaded.base, loaded.proof, tuple(values), old_rows),
                'Metadata bytes differ')
        x = deepcopy(loaded.overlay); x['framesReplacement']['literalFields'].remove('ppu')
        refused(lambda: admit(x), 'Frame delta fields')
    group('metadata_complete_bytes_and_explicit_frame_obligation_are_required', metadata_preimages)

    def no_publication_on_refusal():
        target = out / 'never-written.g.cs'
        refused(lambda: generate(root, overlay_path, overlay_sha, target, '0' * 64), 'generated-source SHA')
        assert not target.exists() and not target.with_suffix('.recipe.json').exists()
        existing = out / 'existing.g.cs'; existing.write_bytes(b'preserve')
        refused(lambda: generate(root, overlay_path, overlay_sha, existing), 'Fresh output')
        assert existing.read_bytes() == b'preserve'
    group('wrong_expected_source_hash_and_existing_output_refuse_before_publication', no_publication_on_refusal)

    def committed_export_boundary():
        source_root = Path(__file__).resolve().parents[3]
        binding = SourceCommitBinding.verify(root, source_root, source_commit)
        assert len(binding.files) == 23 and len(binding.historical_source_correspondence) == 4
        assert all(p['byteRelation'] in ('RAW_EXACT', 'LINE_ENDINGS_ONLY') and
                   len(p['gitBlobSHA256']) == len(p['exportSHA256']) == 64 for p in binding.files)
        clone = out/'mutated-export'
        for relative in [*(AREA + name for name in SOURCES), *EXTRA_SOURCES]:
            path = clone/relative; path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((source_root/relative).read_bytes())
        target = clone/AREA/'block_repacker.py'
        raw = target.read_bytes(); target.write_bytes(b'#changed\n' + raw)
        try:
            SourceCommitBinding.verify(root, clone, source_commit)
        except ValueError as error:
            assert 'Source export differs' in str(error)
        else:
            raise AssertionError('Uncommitted source mutation admitted')
        try:
            SourceCommitBinding.verify(root, source_root, '0'*40)
        except ValueError as error:
            assert 'Exact commit object required' in str(error)
        else:
            raise AssertionError('Missing source commit admitted')
        tree = subprocess.run(['git', '-C', str(root), 'rev-parse', source_commit + '^{tree}'],
                              capture_output=True, timeout=10, check=True).stdout.strip().decode('ascii')
        assert len(tree) == 40
        try:
            SourceCommitBinding.verify(root, source_root, tree)
        except ValueError as error:
            assert 'Exact commit object required' in str(error)
        else:
            raise AssertionError('Tree object mislabeled as source commit')
    group('actual_committed_export_raw_hash_fields_and_changed_or_missing_source_refusal', committed_export_boundary)

    def historical_output_not_new_candidate():
        path = out/'private-asset-result.json'
        raw = canonical(loaded.proof); path.write_bytes(raw)
        value = dict(path=path.relative_to(root).as_posix(), bytes=len(raw), sha256=digest(raw))
        refused(lambda: asset_qualification(root, value, source_commit, pin), 'producer action/overlay')
        data = dict(passed=True, state='SOURCE_BOUND_ASSET_CANDIDATE_PENDING_BUILD_AND_NATIVE',
                    freshProductionCandidate=True, frozenPrivateOutputsReused=False,
                    allTenAssetHashesMatchFrozenProof=True, sourceBinding=dict(sourceCommit=source_commit),
                    layoutOverlay=dict(path=pin.path, bytes=pin.size, sha256='0'*64))
        raw = canonical(data); path.write_bytes(raw); value.update(bytes=len(raw),sha256=digest(raw))
        refused(lambda: asset_qualification(root, value, source_commit, pin), 'producer action/overlay')
    group('historical_private_outputs_and_wrong_overlay_cannot_supply_new_production_receipt', historical_output_not_new_candidate)

    result = dict(passed=True, state='PRIVATE_PURE_SOURCE_FIXTURE_ONLY', groups=groups, groupCount=len(groups),
                  counts=COUNTS, overlaySHA256=overlay_sha, actualClosedTrialReplayed=False, ddsPayloadRead=False,
                  sdkBuilds=0, nativeGameCalls=0, installActions=0,
                  limitations=['Fake filesystem mutations test metadata admission only.',
                               'Closed block transport evidence is reused; no DDS/GPU/shader/performance proof is added.'])
    (out / 'FIXTURE_RESULT.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8', newline='\n')
    print(json.dumps(dict(passed=True, groups=len(groups), result=str(out / 'FIXTURE_RESULT.json'))))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--source-commit', required=True)
    parser.add_argument('--overlay', type=Path, required=True)
    parser.add_argument('--overlay-sha256', required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    run(args.repo.resolve(), args.overlay.resolve(), args.overlay_sha256, args.out.resolve(), args.source_commit)
