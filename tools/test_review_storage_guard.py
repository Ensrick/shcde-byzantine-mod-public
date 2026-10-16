import importlib.util
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

PATH = Path(__file__).resolve().parents[1] / 'art/tools/review_storage_guard.py'
SPEC = importlib.util.spec_from_file_location('review_storage_guard', PATH)
guard = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(guard)


class ReviewStorageGuardTests(unittest.TestCase):
    def test_small_generation_reserves_real_estimate(self):
        backend = Mock()
        with patch.object(guard, '_load_guard', return_value=backend):
            reserved = guard.check_review_frames(384, 384, 32)
        self.assertGreater(reserved, 384 * 384 * 4 * 32)
        backend.preflight.assert_called_once_with(reserved / 1024 ** 3)

    def test_all_views_share_one_generation_budget(self):
        backend = Mock()
        with patch.object(guard, '_load_guard', return_value=backend):
            first = guard.check_review_frames(1024, 1024, 128)
            with self.assertRaisesRegex(RuntimeError, '1 GiB'):
                guard.check_review_frames(1024, 1024, 128, accumulated_bytes=first)
        self.assertEqual(backend.preflight.call_count, 1)

    def test_oversized_first_view_stops_before_backend(self):
        with patch.object(guard, '_load_guard') as load:
            with self.assertRaisesRegex(RuntimeError, '1 GiB'):
                guard.check_review_frames(4096, 4096, 32)
        load.assert_not_called()

    def test_refused_disk_reservation_propagates(self):
        backend = Mock()
        backend.preflight.side_effect = RuntimeError('Disk reserve unavailable')
        with patch.object(guard, '_load_guard', return_value=backend):
            with self.assertRaisesRegex(RuntimeError, 'Disk reserve unavailable'):
                guard.check_review_frames(384, 384, 32)

    def test_invalid_counts_never_allocate(self):
        for values in [(0, 512, 20), (512, -1, 20), (512, 512, True), (512, 512, 2.5)]:
            with self.subTest(values=values), self.assertRaises(ValueError):
                guard.check_review_frames(*values)


if __name__ == '__main__':
    unittest.main()
