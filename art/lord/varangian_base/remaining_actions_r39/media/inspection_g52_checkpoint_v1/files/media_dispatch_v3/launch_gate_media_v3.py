"""Observe a fresh sustained launch gate AFTER potentially slow input validation."""
import math
import time


def post_validation_gate(api, gate_start, record, clock=time.monotonic, sleep=time.sleep):
    start = clock()
    stable = None
    samples = 0
    minimum = math.inf
    while True:
        free = api.ram()
        now = clock()
        samples += 1
        if free >= 5.5:
            stable = stable if stable is not None else now
            minimum = min(minimum, free)
        else:
            stable = None
            minimum = math.inf
        if now - gate_start >= 300:
            raise ValueError('Post-validation sustained5.5GiB/15s gate held; no native launch')
        if stable is not None and now - stable >= 15:
            # This observation belongs to launch, not the older pre-hash sample.
            launch_free = api.ram()
            if launch_free >= 5.5:
                record.update(post_validation_gate_elapsed_seconds=clock() - start,
                              post_validation_sustained_seconds=now - stable,
                              post_validation_memory_samples=samples,
                              post_validation_sustained_minimum_gib=min(minimum, launch_free),
                              fresh_launch_available_gib=launch_free)
                return launch_free
            stable = None
            minimum = math.inf
        sleep(.5)
