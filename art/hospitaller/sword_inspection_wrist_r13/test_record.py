"""Real receipt acceptance and explicit corruption refusal, not cloth QA."""
import copy
import json
import sys
from pathlib import Path

from record import validate


root = Path(sys.argv[1])
inputs = [json.loads((root/p).read_text()) for p in ('cloth_a/bake.json', 'audit_b.json', 'media_a/media.json')]
validate(*inputs)
mutations = [(1, 'maximum_mount_error', .1), (1, 'body_loop_endpoint_degrees', 1),
             (1, 'r13_original_motion_max_error_degrees', 1), (1, 'r13_held_face_max_error_degrees', 71),
             (1, 'native_limits_preserved', False), (0, 'final_live_physics', 1),
             (2, 'source_duration_ms', 10000), (2, 'candidate_sha256', 'wrong')]
for index, key, value in mutations:
    data = copy.deepcopy(inputs)
    data[index][key] = value
    try:
        validate(*data)
    except AssertionError:
        continue
    raise AssertionError('Corruption was accepted: '+key)
print('9 actual receipt acceptance/refusal checks PASS; not an independent animation review')
