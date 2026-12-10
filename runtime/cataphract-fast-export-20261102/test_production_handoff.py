"""Use the real film-field observer, production queue and packet encoder."""
from types import SimpleNamespace as NS
import unittest

import numpy as np

from native_packet import encode
from packet_pipeline import PacketEncodePipeline
from production_handoff import ProductionHandoff


class ProductionTraceTests(unittest.TestCase):
    def setUp(self):
        self.trace = ProductionHandoff()
        names = ["core_lamellar_steel"] + [f"core_{index}" for index in range(7)]
        names += [f"horse_{index}" for index in range(6)]
        entries = [name + "__face_6" for name in names]
        self.plan = NS(width=1536, height=1034,
                       placements=[(entry, index*8, 0) for index, entry in enumerate(entries)])
        self.boxes = {entry:(2, 3, 4, 4) for entry in entries}
        self.key = (names[0], 2, 6)
        self.rgba = np.zeros((1034,1536,4), dtype=np.float32)
        self.rgba[1:3,1:3] = (.25, .2, .1, 1.)
        weight = self.rgba[:,:,3].copy()
        self.fields = NS(rgba=self.rgba.view(), weight=weight, aid=weight*2, team=weight*.5)
        for values in vars(self.fields).values():
            values.flags.writeable = False

    def observe(self):
        self.trace.native_film(5, self.plan, self.boxes, self.fields)
        self.assertIsNone(self.trace.film)
        self.trace.native_film(6, self.plan, self.boxes, self.fields)
        crop = self.rgba[:4,:4].copy()
        depth = np.ones((4,4), dtype=np.float32)*2
        team = crop[:,:,3]*.5
        return crop, depth, team

    def test_coverage_reaches_immutable_queue_with_the_exact_fields(self):
        source = self.observe()
        self.trace.callback(self.key, source, (2,3))
        output = []
        with PacketEncodePipeline(encoder=encode, sink=lambda *row: output.append(row),
                                  observe_copied=self.trace.queue_copy) as queue:
            queue.submit(self.key, *source, (2,3))
            source[0][:] = 0
        self.assertEqual(len(output), 1)
        row = self.trace.rows[self.key[0]]
        self.assertEqual((row["nativePositiveAlpha"], row["callbackPositiveAlpha"], row["queuePositiveAlpha"]),
                         (4,4,4))
        self.assertEqual(row["callbackSha256"], row["queueSha256"])
        self.assertTrue(row["queueInputReadonly"])
        self.assertIsNone(self.trace.first_difference)

    def test_detaches_empty_readback_before_any_queue_admission(self):
        self.rgba[:] = 0
        self.observe()
        self.assertEqual(self.trace.rows[self.key[0]]["nativePositiveAlpha"], 0)
        with self.assertRaisesRegex(RuntimeError, "Complete production target"):
            self.trace.verify_complete_stream()

    def test_detects_first_changed_handoff(self):
        source = self.observe()
        source[0][:] = 0
        with self.assertRaisesRegex(RuntimeError, "native-to-callback"):
            self.trace.callback(self.key, source, (2,3))
        self.assertEqual(self.trace.first_difference["boundary"], "native-to-callback")

    def test_detects_queue_copy_drift(self):
        source = self.observe()
        self.trace.callback(self.key, source, (2,3))
        source[2][:] = 0
        with self.assertRaisesRegex(RuntimeError, "callback-to-queue-copy"):
            with PacketEncodePipeline(encoder=encode, sink=lambda *_: None,
                                      observe_copied=self.trace.queue_copy) as queue:
                queue.submit(self.key, *source, (2,3))
        self.assertEqual(self.trace.first_difference["boundary"], "callback-to-queue-copy")
