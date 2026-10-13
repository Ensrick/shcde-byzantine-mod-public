"""Offline negative metadata/path cases; no rendering, encoding or deletion."""
import copy
import unittest
from media_common import (ROOT, VIEWS, FRAMES, FRAME_COUNT, SIZE, FPS, SECONDS,
                          ACTOR_SHA256, CAPE, frame_names, validate_manifest,
                          ensure_owned_frame_folder)


class MediaManifestChecks(unittest.TestCase):
    def setUp(self):
        self.record = {
            'view': 'rear', 'frame_numbers': list(FRAMES), 'dimensions': list(SIZE),
            'playback_fps': FPS, 'duration_seconds': SECONDS,
            'actor_source_sha256': ACTOR_SHA256, 'cape_object': CAPE, 'native_saves': 0,
            'frames': {name: 'a' * 64 for name in frame_names()}}

    def test_complete_manifest(self):
        self.assertEqual(FRAME_COUNT, 60)
        self.assertEqual(FRAMES[0], 240)
        self.assertEqual(FRAMES[-1], 358)
        validate_manifest(self.record, 'rear')

    def test_reject_missing_frame(self):
        record = copy.deepcopy(self.record)
        del record['frames']['041.png']
        with self.assertRaises(AssertionError):
            validate_manifest(record, 'rear')

    def test_reject_extra_end_pose(self):
        record = copy.deepcopy(self.record)
        record['frame_numbers'].append(360)
        with self.assertRaises(AssertionError):
            validate_manifest(record, 'rear')

    def test_reject_timeline_actor_resolution_save_or_view_change(self):
        for field, bad in [('playback_fps', 60), ('duration_seconds', 1),
                           ('actor_source_sha256', 'damaged'), ('dimensions', [360, 432]),
                           ('native_saves', 1), ('cape_object', 'old static cape'), ('view', 'quarter')]:
            with self.subTest(field=field):
                record = copy.deepcopy(self.record)
                record[field] = bad
                with self.assertRaises(AssertionError):
                    validate_manifest(record, 'rear')

    def test_only_exact_owned_frame_folder(self):
        for view in VIEWS:
            path = ROOT / ('review__' + view) / (view + '_walk')
            self.assertEqual(ensure_owned_frame_folder(ROOT, path, view), path.resolve())
        for path in (ROOT.parent / 'boot_gold_r34/review__rear/rear_walk',
                     ROOT / 'review__rear', ROOT / 'native_v2',
                     ROOT / 'review__rear/../../foreign/rear_walk'):
            with self.subTest(path=path):
                with self.assertRaises(AssertionError):
                    ensure_owned_frame_folder(ROOT, path, 'rear')


if __name__ == '__main__':
    unittest.main()
