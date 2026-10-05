"""Offline replay of the diagnostic report's causal links and failure reporting."""
import unittest
from analyze_combat_trace import analyze


class TraceChecks(unittest.TestCase):
    def test_replay(self):
        rows = [dict(seq=1, kind='melee_pre', attackerIdentity='byzantine:sentinel', victimIdentity='stock:27', reason='pre-eligible'),
                dict(seq=2, kind='shield_decision', preEvent=1, reason='chance-kept'),
                dict(seq=3, kind='audio_final', clip='native unknown bang', pcm='float32:abc', bank=242, repeatRun=8,
                     sameClipNominalOverlaps=2, request=10),
                dict(seq=4, kind='audio_final', clip='shield 2', pcm='float32:def', bank=None, repeatRun=1,
                     origin='shield:melee=1:attacker=2:victim=3:clock=4', request=11, matchesExpectedCustom=True),
                dict(seq=5, kind='sfx_result', request=10, finalCalls=2),
                dict(seq=6, kind='sfx_result', request=12, finalCalls=0),
                dict(seq=7, kind='summary', dropped=3, writerError=None)]
        result = analyze(rows)
        self.assertEqual(result['clips']['native unknown bang']['max_repeat_run'], 8)
        self.assertEqual(result['clips']['native unknown bang']['unattributed'], 1)
        self.assertEqual(result['clips']['shield 2']['exact_shield_origins'], 1)
        self.assertEqual(result['matchups'][0]['attacker'], 'byzantine:sentinel')
        self.assertEqual(result['requests_without_final'], 1)
        self.assertEqual(len(result['requests_with_multiple_final_calls']), 1)
        self.assertEqual(len(result['loss_reports']), 1)
        self.assertEqual(result['unexpected_custom_shield_clips'], [])

    def test_direct_and_overridden(self):
        result = analyze([dict(seq=1, kind='audio_final', clip='overridden', request=None, matchesExpectedCustom=False)])
        self.assertEqual(result['final_without_sfx_request'], 1)
        self.assertEqual(len(result['unexpected_custom_shield_clips']), 1)


if __name__ == '__main__':
    unittest.main()
