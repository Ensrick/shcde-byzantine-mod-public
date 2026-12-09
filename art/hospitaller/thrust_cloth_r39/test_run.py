"""Small production preflight tests; no Blender or memory-pressure tests."""
import unittest

from run import launch_allowed


class LaunchReserveTests(unittest.TestCase):
    def test_physical_deficit_refuses(self):
        self.assertFalse(launch_allowed(int(9.737 * 1024**3), 30 * 1024**3))

    def test_commit_deficit_refuses(self):
        self.assertFalse(launch_allowed(24 * 1024**3, 21 * 1024**3))

    def test_exact_boundary_accepts(self):
        self.assertTrue(launch_allowed(18 * 1024**3, 22 * 1024**3))

    def test_one_byte_below_either_refuses(self):
        self.assertFalse(launch_allowed(18 * 1024**3 - 1, 22 * 1024**3))
        self.assertFalse(launch_allowed(18 * 1024**3, 22 * 1024**3 - 1))


if __name__ == '__main__':
    unittest.main()
