"""Pure regression for the original dense and proposed sparse binding clocks."""

from bisect import bisect_right
from math import floor
import unittest

from fast_binding import binding_key_points


def dense_value(clock, phase, time):
    """Evaluate the old recipe's adjacent sampled indicator values directly."""
    left_frame = floor(time)
    right_fraction = time - left_frame
    left_index = min(max(left_frame, 0), len(clock) - 1)
    right_index = min(max(left_frame + 1, 0), len(clock) - 1)
    return (1 - right_fraction) * (clock[left_index] == phase) + right_fraction * (clock[right_index] == phase)


def sparse_value(frames, values, time):
    right = bisect_right(frames, time)
    if right == 0:
        return values[0]
    if right == len(frames):
        return values[-1]
    left = right - 1
    fraction = (time - frames[left]) / (frames[right] - frames[left])
    return values[left] + fraction * (values[right] - values[left])


class BindingKeyPointsTests(unittest.TestCase):
    def assert_clock_parity(self, clock, phase_count, steps):
        curves = binding_key_points(clock, phase_count)
        for phase, curve in enumerate(curves):
            frames, values = zip(*curve)
            self.assertEqual(frames, tuple(sorted(set(frames))))
            for step in range(-2 * steps, steps * (len(clock) + 2)):
                time = step / steps
                self.assertEqual(sparse_value(frames, values, time), dense_value(clock, phase, time),
                                 (phase, time, curve))
        return curves

    def test_greeting_complete_integers_and_halves(self):
        clock = (0,) * 241 + tuple(range(1, 433))
        curves = self.assert_clock_parity(clock, 433, 2)
        self.assertEqual(len(clock) * len(curves), 291409)
        self.assertEqual(sum(map(len, curves)), 1298)
        self.assertEqual(curves[0], ((0, 1.0), (240, 1.0), (241, 0.0)))
        self.assertEqual(curves[-1], ((671, 0.0), (672, 1.0)))

    def test_contiguous_and_repeated_runs_with_single_zero_gap(self):
        self.assert_clock_parity((0, 0, 1, 0, 0, 2, 2, 1, 0, 2, 2), 3, 4)
        self.assertEqual(self.assert_clock_parity((0,), 1, 4), (((0, 1.0),),))

    def test_invalid_or_incomplete_clock(self):
        for clock, phase_count in (((), 1), ((0,), 2), ((1,), 1), ((-1, 0), 1), ((0,), 0),
                                   ((False,), 1), ((0, 1.5), 2), ((0,), 1.0)):
            with self.subTest(clock=clock, phase_count=phase_count), self.assertRaises(ValueError):
                binding_key_points(clock, phase_count)


if __name__ == '__main__':
    unittest.main()
