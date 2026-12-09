"""Small production preflight tests; no Blender or memory-pressure tests."""
import unittest

from run import launch_allowed


class LaunchReserveTests(unittest.TestCase):
    def test_measured_host_can_admit_short_job(self):
        self.assertTrue(launch_allowed(int(9.737 * 1024**3), 30 * 1024**3, 3 * 2**30))

    def test_commit_deficit_refuses(self):
        self.assertFalse(launch_allowed(24 * 2**30, 6 * 2**30, 3 * 2**30))

    def test_exact_boundary_accepts(self):
        self.assertTrue(launch_allowed(7 * 2**30, 7 * 2**30, 3 * 2**30))

    def test_one_byte_below_either_refuses(self):
        self.assertFalse(launch_allowed(7 * 2**30 - 1, 7 * 2**30, 3 * 2**30))
        self.assertFalse(launch_allowed(7 * 2**30, 7 * 2**30 - 1, 3 * 2**30))


if __name__ == '__main__':
    unittest.main()
