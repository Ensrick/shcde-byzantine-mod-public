"""Bounded offline regression of exact checker AST on retained native matrices.

This neither imports bpy nor evaluates an actor. Native full-domain checking
and visual/contact acceptance remain separate.
"""
from pathlib import Path
import argparse
import ast
import copy
import hashlib
import json
import time

import numpy as np


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def production_gate(tree, variable):
    matches = [node for node in ast.walk(tree) if isinstance(node, ast.Expr)
               and isinstance(node.value, ast.Call)
               and isinstance(node.value.func, ast.Name) and node.value.func.id == 'require'
               and node.value.args and isinstance(node.value.args[0], ast.Compare)
               and isinstance(node.value.args[0].left, ast.Name)
               and node.value.args[0].left.id == variable]
    require(len(matches) == 1, 'Exact single production gate required:' + variable)
    return compile(ast.fix_missing_locations(ast.Module(body=matches, type_ignores=[])), '<production-gate>', 'exec')


def main():
    started = time.monotonic()
    parser = argparse.ArgumentParser()
    parser.add_argument('--diagnostic', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    own = Path(__file__).resolve().parent
    old = own / 'review_motion.py'
    diagnostic_checker = own / 'review_motion_v2_diagnostic.py'
    new = own / 'review_motion_v3_links.py'
    expected = {
        old: '2c6605549f716dccd3b18800c5cff7c802301e2d730d10fe2201e59880632052',
        diagnostic_checker: 'db1fee4f10903f7e5416f4508ede7ca80acdfe88d1dfae567ed289053990e39e',
        args.diagnostic: '7adf1637db9c8ac17adb194b6fcc7f2ad3918d7a943bf5a67c9d70ea74d99493',
    }
    require(all(sha(path) == digest for path, digest in expected.items()), 'Retained evidence changed')
    out = args.output.resolve()
    work = Path('D:/CodexArtWork/Lord_Greeting_R42').resolve()
    require(out.is_relative_to(work) and out != work and not out.exists(), 'Fresh private output required')
    data = json.loads(args.diagnostic.read_text(encoding='utf-8'))
    rows = data['chain_bones']
    fk = {name: np.asarray(row['predicted_fk_matrix']) for name, row in rows.items()}
    actual = {name: np.asarray(row['actual_pose_matrix']) for name, row in rows.items()}
    parents = {name: row['parent'] for name, row in rows.items()}
    tree = ast.parse(new.read_text(encoding='utf-8'))
    helper = [node for node in tree.body if isinstance(node, ast.FunctionDef)
              and node.name == 'saved_arm_link_errors']
    require(len(helper) == 1, 'Exact production helper required')
    namespace = {'np': np, 'require': require}
    exec(compile(ast.fix_missing_locations(ast.Module(body=helper, type_ignores=[])), str(new), 'exec'), namespace)
    link_errors = namespace['saved_arm_link_errors']
    old_gate = production_gate(ast.parse(old.read_text(encoding='utf-8')), 'fk_error')
    new_gate = production_gate(tree, 'fk_link_error')
    checks = []

    def refuses(label, operation):
        try:
            operation()
        except (ValueError, KeyError, np.linalg.LinAlgError) as error:
            checks.append(dict(name=label, outcome='EXPECTED_REFUSAL', error=str(error)))
        else:
            raise AssertionError('Unexpected acceptance:' + label)

    def check_links(predicted, parent_names, observed):
        errors = link_errors(predicted, parent_names, observed)
        maximum = max(errors.values())
        exec(new_gate, {'require': require, 'fk_link_error': maximum})
        return errors

    raw_error = max(float(np.max(np.abs(fk[name] - actual[name]))) for name in data['target_bones'])
    require(raw_error == data['fk_error'], 'Actual old scalar reproduction differs')
    refuses('ACTUAL_RETAINED_FRAME2_5_OLD_GLOBAL_RED',
            lambda: exec(old_gate, {'require': require, 'fk_error': raw_error}))
    errors = check_links(fk, parents, actual)
    checks.append(dict(name='ACTUAL_RETAINED_FRAME2_5_NEW_LINK_GREEN', outcome='PASS',
                       max_error=max(errors.values()), links=len(errors)))
    for name, index, change in [('hand_r', (2, 3), 1e-4),
                                ('Lord_R26_L_Shoulder', (0, 0), 1e-4)]:
        bad = copy.deepcopy(actual)
        bad[name][index] += change
        refuses('ACTUAL_HOSTILE_' + name, lambda bad=bad: check_links(fk, parents, bad))
    missing = dict(actual)
    del missing['hand_r']
    refuses('MISSING_ACTUAL_LINK', lambda: check_links(fk, parents, missing))
    refuses('EMPTY_INVENTORY', lambda: check_links({}, {}, {}))
    bad_parents = dict(parents, hand_r='ABSENT_PARENT')
    refuses('INVALID_PARENT', lambda: check_links(fk, bad_parents, actual))
    identity = {'root': np.eye(4)}
    for value, accepted in [(2.999e-6, True), (3e-6, False)]:
        observed = {'root': np.eye(4)}
        observed['root'][0, 3] = value
        if accepted:
            check_links(identity, {'root': None}, observed)
            checks.append(dict(name='SYNTHETIC_STRICT_BOUND_JUST_BELOW', outcome='PASS'))
        else:
            refuses('SYNTHETIC_STRICT_BOUND_EQUAL_REFUSED',
                    lambda: check_links(identity, {'root': None}, observed))
    require(all(sha(path) == digest for path, digest in expected.items()), 'Evidence changed during test')
    elapsed = time.monotonic() - started
    require(elapsed < 30, 'Offline test work cap exceeded')
    receipt = dict(schema='lord_r42_saved_arm_links_offline_regression/1', status='PASS_OFFLINE_SCOPED',
                   sources={str(path.resolve()): sha(path) for path in [old, diagnostic_checker, new, Path(__file__), args.diagnostic]},
                   actual_frame=data['frame'], old_raw_global_error=raw_error,
                   new_per_link_errors=errors, maximum_link_error=max(errors.values()),
                   unchanged_strict_link_bound=3e-6, checks=checks, elapsed_seconds=elapsed,
                   limitations='Exact production helper and gate AST with captured native frame2.5 matrices only. Synthetic cases test refusals, not anatomy. No native evaluation, actor change, complete trajectory, contact, visual or author acceptance.')
    out.mkdir(parents=True, exist_ok=False)
    path = out / 'REGRESSION.json'
    path.write_text(json.dumps(receipt, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(dict(path=str(path), sha256=sha(path), status=receipt['status'], checks=len(checks), elapsed_seconds=elapsed)))


if __name__ == '__main__':
    main()
