"""Prove the new dispatcher differs only by the declared resource/path/proof edits.

Source reads only: never import either dispatcher or run its native entry.
"""
import ast
import difflib
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent/'retry_quiet_capacity.py'
CHILD = HERE/'cpu_cloth_dispatch.py'
PARENT_SHA = '1798fec6de14c89cdb1057d5c39a45048c97f3c1aac0cbebe7cac8f887c6cd30'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace_once(text, before, after):
    if text.count(before) != 1:
        raise AssertionError('Declared resource-only hunk differs: '+before[:100])
    return text.replace(before, after)


def verify():
    assert sha(PARENT) == PARENT_SHA
    original = PARENT.read_text('utf-8'); candidate = CHILD.read_text('utf-8')
    old_doc = ast.get_docstring(ast.parse(original))
    new_doc = ast.get_docstring(ast.parse(candidate))
    reconstructed = replace_once(candidate, new_doc, old_doc)
    tree = ast.parse(candidate)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in ('validate_capped_job', 'require_capped_job'):
            reconstructed = replace_once(reconstructed, ast.get_source_segment(candidate, node)+'\n\n\n', '')
    changes = [
        ('import importlib.util\n', ''),
        ('OWN = Path(__file__).resolve().parent.parent', 'OWN = Path(__file__).resolve().parent'),
        ("PARENT_WRAPPER = OWN / 'retry_quiet_capacity.py'\nPARENT_WRAPPER_SHA = '"+PARENT_SHA+"'\n", ''),
        ('return available_gib >= 9. and not processes', 'return available_gib >= 16. and not processes'),
        ("\"'entry_gib': 6.\": \"'entry_gib': 9.\"", "\"'entry_gib': 6.\": \"'entry_gib': 16.\""),
        ("require(quiet_ready(9., []), 'Exact9GiB/empty inventory should be eligible')",
         "require(quiet_ready(16., []), 'Exact16GiB/empty inventory should be eligible')"),
        ('exact9gib_empty_process_boundary=True', 'exact16gib_empty_process_boundary=True'),
        ("    require(c.sha(PARENT_WRAPPER) == PARENT_WRAPPER_SHA, 'Original physical-only wrapper changed')\n", ''),
        ('    evidence[str(PARENT_WRAPPER)] = PARENT_WRAPPER_SHA\n', ''),
        ('    actual_job = require_capped_job()  # Before any install, case read or queue.\n', ''),
        ('        actual_job_guard=actual_job,\n', ''),
        ("status='RESOURCE_ONLY_CPU_CLOTH_9GIB_RETRY_INPUT'", "status='RESOURCE_ONLY_QUIET_CAPACITY_RETRY_INPUT'"),
        ("        profile='CPU cloth only; 9GiB physical admission under separate 3GiB Job envelope',\n", ''),
        ('        parent_physical_only_wrapper=str(PARENT_WRAPPER), parent_physical_only_wrapper_sha256=PARENT_WRAPPER_SHA,\n', ''),
        ('entry_ram_gib=9,', 'entry_ram_gib=16,'),
        ('clock()-gate_start < 90,', 'clock()-gate_start < 1800,'),
        ('/9GiB/90s gate', '/9GiB/1800s gate'),
        ("\"'gate_seconds': 300.\": \"'gate_seconds': 90.\"", "\"'gate_seconds': 300.\": \"'gate_seconds': 1800.\""),
        ('elapsed=90.)', 'elapsed=1800.)'),
        ("'expired90s'", "'expired1800s'"),
        ('pre_native_wait_bound_seconds=90,', 'pre_native_wait_bound_seconds=1800,'),
        ('CPU_CLOTH_9GIB_SOLVE_LAUNCH.json', 'QUIET_CAPACITY_SOLVE_LAUNCH.json'),
        ("load('_r43_cpu_cloth_9gib_dispatch'", "load('_r43_quiet_capacity_retry_dispatch'"),
    ]
    for before, after in changes:
        reconstructed = replace_once(reconstructed, before, after)
    # Two focused synthetic boundary literals and two diagnostic strings.
    assert reconstructed.count('8.999') == 2
    reconstructed = reconstructed.replace('8.999', '15.999')
    assert reconstructed.count('now - gate_start < 90') == 2
    reconstructed = reconstructed.replace('now - gate_start < 90', 'now - gate_start < 1800')
    assert reconstructed.count('9GiB') == 2
    reconstructed = reconstructed.replace('9GiB', '16GiB')
    assert reconstructed == original, 'An undeclared non-resource source edit exists'
    return {'schema': 'lord_r43_cpu_cloth_resource_diff/1',
            'status': 'PASS_EXACT_DECLARED_RESOURCE_ONLY_SOURCE_DIFF',
            'parent_path': str(PARENT), 'parent_sha256': sha(PARENT),
            'candidate_path': str(CHILD), 'candidate_sha256': sha(CHILD),
            'old_physical_entry_gib': 16, 'new_cpu_cloth_physical_entry_gib': 9,
            'old_pre_native_queue_seconds': 1800, 'new_pre_native_queue_seconds': 90,
            'source_native_body_physics_clock_failure_history_unchanged': True,
            'parent_and_new_proof_binding_added': True,
            'new_resource_guard_requires_actual_3gib_kill_on_close_job': True,
            'old_wrapper_executed': False, 'new_wrapper_executed': False,
            'native_launches': 0,
            'diff': ''.join(difflib.unified_diff(original.splitlines(True), candidate.splitlines(True),
                                               fromfile=str(PARENT), tofile=str(CHILD)))}


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
