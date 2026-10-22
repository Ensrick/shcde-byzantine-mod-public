"""Bounded source-bound candidate Preview index generator; never builds/installs."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from layout_overlay import LoadedOverlay, PinnedDocument, digest, require
from source_binding import SourceCommitBinding

LEGACY = 'runtime/troop-dds-20261012/transform/release.py'
LEGACY_SHA = 'c086b749b2c2b6199d2dca5a0729607ca3f441b78a72bc17ccb80d03d36feff6'


def legacy_module(root):
    path = root / LEGACY
    require(digest(path.read_bytes().replace(b'\r\n', b'\n')) == LEGACY_SHA, 'Reviewed legacy generator source changed')
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location('_private_layout_legacy', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PreviewIndexSource:
    """Same fixed data shape and escaping as the reviewed legacy emitter."""

    @staticmethod
    def render(rows):
        literals = ',\n'.join('                ' + json.dumps('\t'.join(map(str, row))) for row in rows)
        return ('// Generated only from the exact recipe-bound accepted DDS contract. No payload reads.\n'
                'using System; using System.IO; using System.Reflection;\n'
                'namespace ByzantineTroopDds { internal static class TrustedPageIndexData {\n'
                ' internal static string OwnerRoot() { return Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location); }\n'
                ' internal static string[] Rows() { return new string[] {\n' + literals + '\n }; }\n} }\n')

    @staticmethod
    def bytes(rows, *, private=False):
        # Match the existing Path.write_text(..., encoding='utf8') platform newline behavior.
        source = PreviewIndexSource.render(rows)
        if private:
            source = source.replace(source.split('\n', 1)[0],
                '// Source-bound one-bank layout candidate. Native/author acceptance pending. No payload reads.', 1)
        return source.replace('\n', os.linesep).encode('utf8')


def fingerprint(value):
    if not re.fullmatch('[0-9a-f]{64}', value):
        raise argparse.ArgumentTypeError('Exact lowercase SHA-256 required')
    return value


def asset_qualification(root, value, commit, overlay_pin):
    """Bind the new production action; historical private output is never the candidate input."""
    require(value is not None, 'New source-bound asset receipt required')
    pin = PinnedDocument.admit(value)
    result = json.loads(pin.read(root, 256 * 1024))
    require(result.get('passed') is True and
            result.get('state') == 'SOURCE_BOUND_ASSET_CANDIDATE_PENDING_BUILD_AND_NATIVE' and
            result.get('freshProductionCandidate') is True and result.get('frozenPrivateOutputsReused') is False and
            result.get('allTenAssetHashesMatchFrozenProof') is True and
            result.get('sourceBinding', {}).get('sourceCommit') == commit and
            result.get('layoutOverlay') == dict(path=overlay_pin.path, bytes=overlay_pin.size, sha256=overlay_pin.sha256),
            'New committed producer action/overlay binding differs')
    return dict(path=pin.path, bytes=pin.size, sha256=pin.sha256)


def generate(root, overlay_path, overlay_sha, output, expected_data_sha=None, *, source_commit=None, asset_receipt=None):
    root, overlay_path, output = root.resolve(), overlay_path.resolve(), output.resolve()
    binding = None if source_commit is None else SourceCommitBinding.verify(root, Path(__file__).resolve().parents[3], source_commit)
    require(overlay_path.is_relative_to(root), 'Overlay outside repository')
    require(output.parent.is_dir() and not output.exists(), 'Fresh output file in existing owned directory required')
    recipe_path, summary_path = output.with_suffix('.recipe.json'), output.with_suffix('.summary.json')
    require(not recipe_path.exists() and not summary_path.exists(), 'Fresh recipe and summary paths required')
    overlay_pin = PinnedDocument(overlay_path.relative_to(root).as_posix(), overlay_path.stat().st_size, overlay_sha)
    asset = None if binding is None else asset_qualification(root, asset_receipt, source_commit, overlay_pin)
    loaded = LoadedOverlay.read(root, overlay_pin)
    legacy_root = Path(__file__).resolve().parents[3]
    legacy = legacy_module(legacy_root)
    admitted = loaded.admit(legacy.trusted_preview_registrations(loaded.base))
    raw = PreviewIndexSource.bytes(admitted.registrations, private=True)
    require(len(raw) <= 128 * 1024, 'Generated source exceeds cap')
    actual = digest(raw)
    require(expected_data_sha is None or expected_data_sha == actual, 'Explicit generated-source SHA differs')
    # Bookend the complete small admission before publishing any output.
    require(LoadedOverlay.read(root, overlay_pin) == loaded, 'Admission inputs changed during generation')
    require(digest((legacy_root / LEGACY).read_bytes().replace(b'\r\n', b'\n')) == LEGACY_SHA,
            'Legacy source changed during generation')
    if binding is not None:
        binding.bookend(root)
    with output.open('xb') as stream:
        stream.write(raw)
    require(output.read_bytes() == raw, 'Generated output readback differs')
    source_files = [Path(__file__), Path(__file__).with_name('layout_overlay.py'), legacy_root / LEGACY]
    recipe = dict(passed=True, schema='troop_dds_layout_index_recipe/1', state='SOURCE_BOUND_INDEX_CANDIDATE_PENDING_BUILD_AND_NATIVE' if binding is not None else 'PRIVATE_NOT_DEPLOYABLE', deployable=False,
                  sourceBinding=None if binding is None else binding.report(),
                  assetQualification=asset,
                  overlay=dict(path=overlay_pin.path, bytes=overlay_pin.size, sha256=overlay_pin.sha256),
                  generatedSource=dict(path=str(output), bytes=len(raw), sha256=actual),
                  generatorSourcePins=[dict(path=str(p.resolve()), bytes=p.stat().st_size,
                                            sha256=digest(p.read_bytes())) for p in source_files],
                  projectProperty='DdsPreviewPageIndexDataSource', previewVersionProspective='0.1.18',
                  registrations=330, pairs=165, legacyAdmissionUnchanged=True,
                  expectedDataHashSupplied=expected_data_sha is not None,
                  ddsPayloadRead=False, buildOrInstallPerformed=False,
                  limits=['Frozen trial evidence is transport proof, not shader/GPU/native/performance acceptance.',
                          'Later packaging must verify all eight actual output DDS bytes and committed source.',
                          'No conversion/1 or accepted/deployable successor contract is emitted.'])
    for path, value in ((recipe_path, recipe), (summary_path, admitted.summary())):
        with path.open('x', encoding='utf8', newline='\n') as stream:
            json.dump(value, stream, indent=2)
            stream.write('\n')
    return recipe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', required=True, type=Path)
    parser.add_argument('--source-commit', required=True)
    parser.add_argument('--asset-receipt', required=True, type=Path)
    parser.add_argument('--asset-receipt-sha256', required=True, type=fingerprint)
    parser.add_argument('--overlay', required=True, type=Path)
    parser.add_argument('--overlay-sha256', required=True, type=fingerprint)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--expected-data-sha256', type=fingerprint)
    args = parser.parse_args()
    asset = args.asset_receipt.resolve()
    require(asset.is_relative_to(args.repo.resolve()), 'Asset receipt outside repository')
    asset_pin = dict(path=asset.relative_to(args.repo.resolve()).as_posix(), bytes=asset.stat().st_size,
                     sha256=args.asset_receipt_sha256)
    result = generate(args.repo, args.overlay, args.overlay_sha256, args.out, args.expected_data_sha256,
                      source_commit=args.source_commit, asset_receipt=asset_pin)
    print(json.dumps(result))


if __name__ == '__main__':
    main()
