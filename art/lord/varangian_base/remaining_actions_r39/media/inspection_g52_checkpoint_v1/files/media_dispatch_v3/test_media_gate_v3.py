"""Targeted old6/new5.5 startup regressions only; no native child or scene."""
from pathlib import Path
import importlib.util
import sys

OWN = Path(__file__).resolve().parent
sys.path.insert(0, str(OWN.parent))
from common import require, sha, write_new


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


old_path = OWN.parent / 'keep_door_contract/launch_gate_v3.py'
new_path = OWN / 'launch_gate_media_v3.py'
old = load('source_gate6', old_path)
new = load('source_media_gate55', new_path)


class Clock:
    def __init__(self):
        self.now = 0.
    def clock(self):
        return self.now
    def sleep(self, seconds):
        self.now += seconds


class Memory:
    def __init__(self, reader):
        self.reader = reader
        self.calls = 0
    def ram(self):
        self.calls += 1
        return self.reader(self.calls)


def fixed(helper, free):
    clock = Clock()
    record = {}
    try:
        result = helper.post_validation_gate(Memory(lambda _: free), 0, record, clock.clock, clock.sleep)
        return {'passed': True, 'launch_gib': result, 'elapsed': clock.now, 'record': record}
    except ValueError:
        return {'passed': False, 'elapsed': clock.now, 'record': record}


old56, new56 = fixed(old, 5.6), fixed(new, 5.6)
require(not old56['passed'] and new56['passed'] and new56['elapsed'] >= 15,
        'Old6 refuses/new5.5 permits5.6 regression failed')
old549, new549 = fixed(old, 5.49), fixed(new, 5.49)
require(not old549['passed'] and not new549['passed'] and new549['elapsed'] >= 300,
        'Below5.5 must refuse both profiles')
clock = Clock()
dipped = []
def late_dip(count):
    if clock.now == 15 and count == 32 and not dipped:
        dipped.append(count)
        return 5.49
    return 5.6
record = {}
require(new.post_validation_gate(Memory(late_dip), 0, record, clock.clock, clock.sleep) == 5.6 and
        dipped and clock.now >= 30.5 and record['post_validation_sustained_minimum_gib'] >= 5.5,
        'Fresh final-sample dip must restart full15s')
clock2 = Clock()
record2 = {}
require(new.post_validation_gate(Memory(lambda _: 5.49 if clock2.now < 1 else 5.6),
                                 0, record2, clock2.clock, clock2.sleep) == 5.6 and clock2.now >= 16,
        'Post-validation low RAM must establish a new full15s gate')
gate_old = old_path.read_text()
gate_new = new_path.read_text()
require(gate_new.replace('5.5', '6') == gate_old, 'Gate diff exceeds parameter/label-only correction')
wrapper_old = (OWN / 'run_media_v2.py').read_text()
wrapper_new = (OWN / 'run_media_v3.py').read_text()
normalized = wrapper_new.replace('FREEZE_V3.json', 'FREEZE_V2.json')
normalized = normalized.replace('from launch_gate_media_v3 import post_validation_gate', 'from launch_gate_v3 import post_validation_gate')
normalized = normalized.replace("'launch_gib': 5.5", "'launch_gib': 6")
normalized = normalized.replace('free >= 5.5', 'free >= 6').replace('sustained5.5GiB/15s', 'sustained6GiB/15s')
require(normalized == wrapper_old, 'Media wrapper diff exceeds root-authorized parameters/receipt labels')
write_new(OWN / 'V3_TEST_RECEIPT.json', {'status': 'PASS targeted media startup regression; no native/motion approval',
                                     'old6_refuses5_6': old56, 'new5_5_accepts5_6_after15s': new56,
                                     'old_and_new_refuse5_49': [old549, new549],
                                     'fresh_final_sample_dip_restarts15s': record,
                                     'post_hash_low_ram_requires_new15s': record2,
                                     'inverse_gate_and_wrapper_diff_exact': True,
                                     'native_launches': 0, 'source_writes': 0,
                                     'v2_wrapper_sha256': sha(OWN / 'run_media_v2.py'),
                                     'v3_wrapper_sha256': sha(OWN / 'run_media_v3.py'),
                                     'media_gate_sha256': sha(new_path), 'test_sha256': sha(Path(__file__))})
print('Root media-only5.5GiB startup old/new regressions passed; exact parameter diff; no native child')
