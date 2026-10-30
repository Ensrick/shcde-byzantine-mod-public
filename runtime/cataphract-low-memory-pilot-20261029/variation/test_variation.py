"""Bounded synthetic CLI controls, separate from actual pilot verification.

Run against an already built Variation.dll. This script never builds, renders,
loads game assets, changes production sources, or invokes an application UI.
"""

import argparse
import copy
import hashlib
import json
import os
import shutil
import struct
import subprocess
import unittest
import zlib
from pathlib import Path


COATS = ['Bay', 'Black', 'IronGrey', 'Chestnut', 'Palomino', 'White']
YELLOW = {1, 3, 4, 5, 6, 9, 12, 13, 14, 17, 19, 20, 21, 22}
PARTS = [f'core_{style}_{finish}{suffix}'
         for style in ['lamellar', 'scale']
         for finish in ['steel', 'fire_gilded'] for suffix in ['', '_black']]
PARTS += ['horse_' + coat for coat in COATS]
for design in range(23):
    PARTS += [f'shield_{design:02d}', f'shield_{design:02d}_black']
    if design in YELLOW:
        PARTS.append(f'shield_{design:02d}_yellow')
PARTS += [f'shadow_{style}_{shape}' for style in ['lamellar', 'scale']
          for shape in ['almond_kite', 'sentinel_round', 'long_kite']]
assert len(PARTS) == len(set(PARTS)) == 80

SOURCE_COMMIT = 'b3b3269eddacc85091784d0eda7616125e156d7b'
SOURCE_HASHES = {
    'NativeLayer.cs': '9b6c8352512b09078f789847b6c603517484b13027b65e9223c0e415bb17463b',
    'NativeAssets.cs': '3c9083e78e8c5259beb858c13566295a59df05c1ba156574d5852677b2db45a0',
    'AppearanceState.cs': '1a049db7494c380338d42ecc06a121c9ea761df4d9a3c80c4c40b705552fc2c7',
}
ARMS = ('original', 'repeat', 'candidate')


def half_bits(value):
    return struct.unpack('<H', struct.pack('<e', value))[0]


def half_value(bits):
    return struct.unpack('<e', struct.pack('<H', bits))[0]


def adjacent(value, direction=1):
    """Adjacent nonnegative IEEE half, including subnormal and zero controls."""
    return half_value(half_bits(value) + direction)


def deflate(data):
    worker = zlib.compressobj(wbits=-15)
    return worker.compress(data) + worker.flush()


def layer(alpha=1.0, team=1.0, red=.25, green=.25, blue=.25,
          depth=1000, x=4, y=4, pixel_changes=None):
    """A4x4 supersample layer. Optional overrides address actual pixel indices."""
    values = [dict(red=red, green=green, blue=blue, alpha=alpha,
                   team=team, depth=depth) for _ in range(16)]
    for index, changes in (pixel_changes or {}).items():
        values[index].update(changes)
    raw = b''.join(struct.pack('<5eH', p['red'], p['green'], p['blue'],
                               p['alpha'], p['team'], p['depth']) for p in values)
    return struct.pack('<4s6H', b'CLY1', 4, 4, x, y, 2, 0) + deflate(raw)


def transparent():
    return layer(alpha=0, team=0, red=0, green=0, blue=0, depth=65535)


def shadow(value=40):
    pixels = bytearray(16 * 16)
    pixels[3 * 16 + 3] = value
    return struct.pack('<4s2H', b'CSH1', 16, 16) + deflate(pixels)


def row(file, face, part, data):
    return dict(action='lance_walk', phase=0, face=face, part=part,
                file=file, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def default_packet(part):
    return shadow() if part.startswith('shadow_') else layer()


def empty_packet(part):
    return shadow(0) if part.startswith('shadow_') else transparent()


def depth_packet(part, tied=False):
    if part.startswith('core_'):
        return layer(team=1, depth=30000)
    if part.startswith('horse_'):
        return layer(team=0, depth=30000 if tied else 30001)
    return empty_packet(part)


class Comparisons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifests = {}
        cls.packet_bytes = {}
        for arm in ARMS:
            directory = ROOT / arm
            directory.mkdir()
            rows = []
            for face in range(8):
                for part in PARTS:
                    file = f'p0_f{face}_{part}'
                    data = default_packet(part)
                    (directory / file).write_bytes(data)
                    cls.packet_bytes[file] = data
                    rows.append(row(file, face, part, data))
            cls.manifests[arm] = dict(
                schema='cat-low-memory-packets/1', synthetic=True,
                directory=str(directory),
                scenarios=[dict(action='lance_walk', phases=[0],
                                width=16, height=16, groundY=12)], packets=rows)
        # Every dotnet child receives these explicitly, including isolated homes
        # inherited from another build launcher. Never change the parent env.
        cls.env = dict(os.environ, DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',
                       DOTNET_GENERATE_ASPNET_CERTIFICATE='false')

    def run_case(self, packets=None, mutate=None, base=default_packet,
                 output_mode=None, missing_arm=None, dll=None):
        manifests = copy.deepcopy(self.manifests)
        directory = ROOT / self._testMethodName
        directory.mkdir()
        changed = {}

        def replace(arm, file, data, relearn=True):
            target = ROOT / arm / file
            if target not in changed:
                changed[target] = target.read_bytes()
            target.write_bytes(data)
            if relearn:
                for entry in manifests[arm]['packets']:
                    if entry['file'] == file:
                        entry.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())

        try:
            if base is not default_packet:
                for arm in ARMS:
                    for entry in manifests[arm]['packets']:
                        replace(arm, entry['file'], base(entry['part']))
            for arm, changes in (packets or {}).items():
                for change in changes:
                    replace(arm, *change)
            if mutate:
                mutate(manifests)
            for arm in ARMS:
                if arm != missing_arm:
                    (directory / f'{arm}.json').write_text(
                        json.dumps(manifests[arm]), encoding='utf-8')
            output = directory / 'report.json'
            old_report = None
            if output_mode == 'existing':
                old_report = b'preserve-existing-report\n'
                output.write_bytes(old_report)
            elif output_mode == 'missing-parent':
                output = directory / 'absent' / 'report.json'
            argv = [ARGS.dotnet, str(Path(dll or ARGS.dll).resolve()),
                    '--original', str(directory / 'original.json'),
                    '--repeat', str(directory / 'repeat.json'),
                    '--candidate', str(directory / 'candidate.json'),
                    '--out', str(output)]
            result = subprocess.run(
                argv, env=self.env, capture_output=True, timeout=90,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            (directory / 'stdout.txt').write_bytes(result.stdout)
            (directory / 'stderr.txt').write_bytes(result.stderr)
            if old_report is not None:
                self.assertEqual(output.read_bytes(), old_report)
                report = None
            else:
                report = json.loads(output.read_text(encoding='utf-8')) if output.exists() else None
            return result.returncode, report, result.stderr.decode(errors='replace')
        finally:
            for target, original in changed.items():
                target.write_bytes(original)

    def quality(self, result, failed='originalCandidate'):
        code, report, error = result
        self.assertEqual(code, 1, error)
        self.assertIsNotNone(report)
        self.assertEqual(report['schema'], 'cat-native-variation-comparison/2')
        self.assertFalse(report['passed'])
        self.assertFalse(report[failed]['passed'])
        return report[failed]

    def passed(self, result):
        code, report, error = result
        self.assertEqual(code, 0, error)
        self.assertEqual(report['schema'], 'cat-native-variation-comparison/2')
        self.assertTrue(report['passed'])
        self.assertTrue(report['synthetic'])
        for arm in ('originalRepeat', 'originalCandidate'):
            self.assertTrue(report[arm]['passed'])
            self.assertEqual(report[arm]['packetPairs'], 640)
            self.assertEqual(report[arm]['compositions'], 13248)
        return report

    def refused(self, result, contains=None):
        code, report, error = result
        self.assertEqual(code, 2, error)
        self.assertIsNone(report)
        self.assertIn('REFUSED', error)
        if contains:
            self.assertIn(contains.lower(), error.lower())

    def test_equal_complete_fixture_and_frozen_sources(self):
        report = self.passed(self.run_case())
        self.assertEqual(report['productionSourceCommit'], SOURCE_COMMIT)
        self.assertEqual(report['productionSourceHashes'], SOURCE_HASHES)

    def test_final_frame_guard_rejects_one_red_mask_byte_at_frame_boundary(self):
        directory = ROOT / self._testMethodName
        directory.mkdir()
        result = subprocess.run(
            [ARGS.dotnet, str(Path(ARGS.dll).resolve()), '--self-test-frame-guard'],
            env=self.env, cwd=directory, capture_output=True, timeout=90,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        (directory / 'stdout.txt').write_bytes(result.stdout)
        (directory / 'stderr.txt').write_bytes(result.stderr)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
        report = json.loads(result.stdout.decode('utf-8'))
        self.assertEqual(report['schema'], 'cat-native-frame-guard-controls/1')
        self.assertIs(report['passed'], True)
        self.assertIs(report['nativeQualification'], False)
        self.assertIs(report['identicalAccepted'], True)
        self.assertIs(report['tamperedMaskRejected'], True)
        self.assertEqual(report['changedMaskBytes'], 1)
        self.assertEqual(report['maximumMaskByteDifference'], 1)
        self.assertEqual({p.name for p in directory.iterdir()},
                         {'stdout.txt', 'stderr.txt'},
                         'Frame-guard self-test must not write a qualification report')

    def test_embedded_production_source_drift_refuses_without_report(self):
        canonical = Path(ARGS.dll).resolve()
        original = canonical.read_bytes()
        original_digest = hashlib.sha256(original).hexdigest()
        pattern = b'Each pixel has premultiplied scene-linear RGB'
        self.assertEqual(original.count(pattern), 1,
                         'Expected one unique frozen NativeLayer comment in the built DLL')
        index = original.index(pattern)
        changed = bytearray(original)
        changed[index] = ord('e')
        self.assertEqual(len(changed), len(original))
        self.assertEqual(sum(a != b for a, b in zip(original, changed)), 1)
        host = ROOT / 'tampered-host'
        host.mkdir()
        copied_dll = host / canonical.name
        for suffix in ('.runtimeconfig.json', '.deps.json'):
            companion = canonical.with_suffix(suffix)
            self.assertTrue(companion.is_file(), str(companion))
            shutil.copyfile(companion, host / companion.name)
        copied_dll.write_bytes(changed)
        try:
            self.refused(self.run_case(dll=copied_dll),
                         'Linked production source differs')
        finally:
            self.assertEqual(hashlib.sha256(canonical.read_bytes()).hexdigest(),
                             original_digest, 'Canonical DLL changed during isolated negative control')

    def test_rgb_one_half_ulp_passes(self):
        report = self.passed(self.run_case(packets={
            'candidate': [('p0_f0_shield_00', layer(red=adjacent(.25)))]}))
        self.assertEqual(report['originalCandidate']['maximumRgbUlpDistance'], 1)

    def test_rgb_two_half_ulps_fails_even_when_final_byte_is_equal(self):
        metrics = self.quality(self.run_case(packets={
            'candidate': [('p0_f0_shield_00', layer(red=half_value(half_bits(.25) + 2)))]}))
        self.assertGreater(metrics['rawRgbUlpViolations'], 0)
        self.assertEqual(metrics['maximumRgbUlpDistance'], 2)

    def test_one_mm_depth_change_passes(self):
        report = self.passed(self.run_case(packets={
            'candidate': [('p0_f0_core_scale_steel', layer(depth=1001))]}))
        self.assertEqual(report['originalCandidate']['maximumDepthDifferenceMm'], 1)

    def test_two_mm_depth_change_fails(self):
        metrics = self.quality(self.run_case(packets={
            'candidate': [('p0_f0_core_scale_steel', layer(depth=1002))]}))
        self.assertGreater(metrics['coveredDepthViolations'], 0)
        self.assertEqual(metrics['maximumDepthDifferenceMm'], 2)

    def test_team_zero_to_adjacent_half_forbidden(self):
        metrics = self.quality(self.run_case(
            base=lambda part: shadow() if part.startswith('shadow_') else layer(team=0),
            packets={'candidate': [('p0_f0_shield_00', layer(team=adjacent(0)))]}))
        self.assertGreater(metrics['constantTeamChanges'], 0)
        self.assertEqual(metrics['maximumTeamUlpDistance'], 1)

    def test_team_one_to_adjacent_half_forbidden(self):
        metrics = self.quality(self.run_case(packets={
            'candidate': [('p0_f0_shield_00', layer(team=adjacent(1, -1)))]}))
        self.assertGreater(metrics['constantTeamChanges'], 0)
        self.assertEqual(metrics['maximumTeamUlpDistance'], 1)

    def test_team_two_half_ulps_fails(self):
        metrics = self.quality(self.run_case(
            base=lambda part: shadow() if part.startswith('shadow_') else layer(team=.5),
            packets={'candidate': [('p0_f0_shield_00', layer(team=half_value(half_bits(.5) + 2)))]}))
        self.assertGreater(metrics['rawTeamUlpViolations'], 0)
        self.assertEqual(metrics['maximumTeamUlpDistance'], 2)

    def test_stable_order_one_team_ulp_propagates_to_legal_composition(self):
        original = layer(alpha=.01, team=half_value(7197), red=0, green=0, blue=0)
        candidate = layer(alpha=.01, team=half_value(7198), red=0, green=0, blue=0)

        def base(part):
            return original if part == 'shield_00' else empty_packet(part)

        report = self.passed(self.run_case(base=base, packets={
            'candidate': [('p0_f0_shield_00', candidate)]}))
        metrics = report['originalCandidate']
        self.assertEqual(metrics['maximumTeamUlpDistance'], 1)
        self.assertEqual(metrics['rawTeamUlpViolations'], 0)
        self.assertEqual(metrics['constantTeamChanges'], 0)
        self.assertGreater(metrics['validatedTeamPropagations'], 0)
        self.assertGreater(metrics['normalChangedMaskBytes'], 0)
        self.assertEqual(metrics['normalMaximumMaskByteDifference'], 1)
        self.assertEqual(metrics['changedMaskBytes'], 0)
        self.assertEqual(metrics['maximumMaskByteDifference'], 0)

    def test_stable_order_one_rgb_ulp_cannot_change_final_rgb_by_more_than_one(self):
        tiny = half_value(1)
        original = layer(alpha=tiny, team=0, red=0, green=0, blue=0)
        candidate = layer(alpha=tiny, team=0, red=tiny, green=0, blue=0)

        def base(part):
            return original if part == 'shield_00' else empty_packet(part)

        metrics = self.quality(self.run_case(base=base, packets={
            'candidate': [('p0_f0_shield_00', candidate)]}))
        self.assertEqual(metrics['maximumRgbUlpDistance'], 1)
        self.assertEqual(metrics['rawRgbUlpViolations'], 0)
        self.assertGreater(metrics['maximumColourByteDifference'], 1)

    def test_original_gap_two_mm_crossing_fails_despite_each_delta_one(self):
        def base(part):
            if part.startswith('horse_'):
                return layer(team=0, depth=30002)
            return depth_packet(part)

        metrics = self.quality(self.run_case(base=base, packets={'candidate': [
            ('p0_f0_core_lamellar_steel', layer(team=1, depth=30000,
                                              pixel_changes={0: dict(depth=30001)})),
            ('p0_f0_horse_Bay', layer(team=0, depth=30002,
                                    pixel_changes={0: dict(depth=30001)}))]}))
        self.assertEqual(metrics['maximumDepthDifferenceMm'], 1)
        self.assertEqual(metrics['coveredDepthViolations'], 0)
        self.assertGreater(metrics['illegalCrossings'], 0)
        self.assertEqual(metrics['maximumCrossingOriginalGapMm'], 2)

    def test_legal_one_mm_crossing_accepts_original_mask_delta_64(self):
        report = self.passed(self.run_case(base=depth_packet, packets={'candidate': [
            ('p0_f0_core_lamellar_steel', layer(team=1, depth=30000,
                                              pixel_changes={0: dict(depth=30001)})),
            ('p0_f0_horse_Bay', layer(team=0, depth=30001,
                                    pixel_changes={0: dict(depth=30000)}))]}))
        metrics = report['originalCandidate']
        self.assertEqual(metrics['maximumDepthDifferenceMm'], 1)
        self.assertEqual(metrics['illegalCrossings'], 0)
        self.assertEqual(metrics['maximumCrossingOriginalGapMm'], 1)
        self.assertGreater(metrics['normalChangedMaskBytes'], 0)
        self.assertEqual(metrics['normalMaximumMaskByteDifference'], 64)
        self.assertEqual(metrics['changedMaskBytes'], 0)
        self.assertEqual(metrics['maximumMaskByteDifference'], 0)

    def test_legal_original_tie_crossing_accepts_original_mask_delta_64(self):
        report = self.passed(self.run_case(
            base=lambda part: depth_packet(part, tied=True), packets={'candidate': [
                ('p0_f0_horse_Bay', layer(team=0, depth=30000,
                                        pixel_changes={0: dict(depth=30001)}))]}))
        metrics = report['originalCandidate']
        self.assertEqual(metrics['illegalCrossings'], 0)
        self.assertEqual(metrics['maximumCrossingOriginalGapMm'], 0)
        self.assertGreater(metrics['normalChangedMaskBytes'], 0)
        self.assertEqual(metrics['normalMaximumMaskByteDifference'], 64)
        self.assertEqual(metrics['changedMaskBytes'], 0)

    def test_repeat_quality_failure_blocks_even_if_candidate_equals_original(self):
        code, report, error = self.run_case(packets={
            'repeat': [('p0_f0_shield_00', layer(red=half_value(half_bits(.25) + 2)))]})
        self.assertEqual(code, 1, error)
        self.assertFalse(report['passed'])
        self.assertFalse(report['originalRepeat']['passed'])
        self.assertTrue(report['originalCandidate']['passed'])
        self.assertGreater(report['originalRepeat']['rawRgbUlpViolations'], 0)

    def test_alpha_change_fails(self):
        metrics = self.quality(self.run_case(packets={
            'candidate': [('p0_f0_shield_00', layer(alpha=.5, team=.5))]}))
        self.assertGreater(metrics['rawAlphaChanges'], 0)

    def test_origin_change_fails(self):
        metrics = self.quality(self.run_case(packets={
            'candidate': [('p0_f0_shield_00', layer(x=6))]}))
        self.assertEqual(metrics['rawOriginExtentChanges'], 1)

    def test_projected_shadow_change_fails_even_if_occluded(self):
        metrics = self.quality(self.run_case(packets={
            'candidate': [('p0_f0_shadow_scale_almond_kite', shadow(41))]}))
        self.assertEqual(metrics['changedShadowBytes'], 1)

    def test_checksum_drift_refuses_without_report(self):
        key = 'p0_f0_shield_00'
        changed = bytearray(self.packet_bytes[key])
        changed[-1] ^= 1
        self.refused(self.run_case(packets={
            'candidate': [(key, bytes(changed), False)]}), 'checksum')

    def test_missing_facing_part_refuses_without_report(self):
        self.refused(self.run_case(mutate=lambda m: m['candidate']['packets'].pop()),
                     'packet domain')

    def test_duplicate_identity_refuses_without_report(self):
        def mutate(manifests):
            manifests['candidate']['packets'].append(manifests['candidate']['packets'][0])
        self.refused(self.run_case(mutate=mutate), 'Duplicate packet identity')

    def test_packet_path_escape_refuses_without_report(self):
        self.refused(self.run_case(mutate=lambda m: m['candidate']['packets'][0].update(
            file='../outside')), 'escapes')

    def test_repeat_packet_root_reuse_refuses(self):
        def mutate(manifests):
            manifests['repeat']['directory'] = manifests['original']['directory']
        self.refused(self.run_case(mutate=mutate))

    def test_candidate_packet_root_reuse_refuses(self):
        def mutate(manifests):
            manifests['candidate']['directory'] = manifests['repeat']['directory']
        self.refused(self.run_case(mutate=mutate))

    def test_missing_repeat_manifest_refuses_without_report(self):
        self.refused(self.run_case(missing_arm='repeat'))

    def test_real_domain_cannot_claim_tiny_synthetic_fixture(self):
        def mutate(manifests):
            for manifest in manifests.values():
                manifest['synthetic'] = False
        self.refused(self.run_case(mutate=mutate))

    def test_mixed_synthetic_classification_refuses(self):
        self.refused(self.run_case(mutate=lambda m: m['candidate'].update(synthetic=False)))

    def test_codec_rejects_source_like_text_without_mutating_production(self):
        # This is a separate codec control. The copied-host test exercises the
        # actual embedded-source gate without touching production sources.
        self.refused(self.run_case(packets={'candidate': [
            ('p0_f0_shield_00', b'// NativeLayer.cs\nnamespace Fake {}\n')]}))

    def test_existing_report_refuses_and_preserves_bytes(self):
        self.refused(self.run_case(output_mode='existing'))

    def test_missing_report_parent_refuses(self):
        self.refused(self.run_case(output_mode='missing-parent'))


def main():
    global ARGS, ROOT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dll', required=True)
    parser.add_argument('--work', required=True, help='New owned output directory')
    parser.add_argument('--dotnet', default='dotnet')
    ARGS = parser.parse_args()
    ROOT = Path(ARGS.work).resolve()
    ROOT.mkdir(parents=True, exist_ok=False)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Comparisons)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    (ROOT / 'TEST_RESULT.json').write_text(json.dumps(dict(
        tests=result.testsRun, failures=len(result.failures), errors=len(result.errors),
        synthetic=True, actualPilotVerified=False,
        productionSourcesMutated=False, builtByThisScript=False,
        expectedReportSchema='cat-native-variation-comparison/2'), indent=2) + '\n',
        encoding='utf-8')
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
