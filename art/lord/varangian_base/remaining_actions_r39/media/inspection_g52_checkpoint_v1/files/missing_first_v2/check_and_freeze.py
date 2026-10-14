"""Targeted offline scheduling/guard equivalence and separate derivative freeze."""
from pathlib import Path
import ast
import json
import sys

OWN = Path(__file__).resolve().parent
MEDIA = OWN.parent
sys.path.insert(0, str(MEDIA))
from common import ROOT, read, sha, write_new, require, unique_phases


def dump(node):
    return ast.dump(node, include_attributes=False)


def functions(tree):
    return {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}


def is_capture_branch(node):
    return (isinstance(node, ast.If) and isinstance(node.test, ast.Call)
            and isinstance(node.test.func, ast.Attribute)
            and isinstance(node.test.func.value, ast.Name)
            and node.test.func.value.id == 'receipt'
            and node.test.func.attr == 'exists')


class ReceiptPath:
    """Only .exists() membership, for the actual snapshot AST expression."""
    def __init__(self, parts, existing):
        self.parts, self.existing = parts, existing

    def __truediv__(self, part):
        return ReceiptPath(self.parts + [part], self.existing)

    def exists(self):
        return (self.parts[0], int(Path(self.parts[-1]).stem)) in self.existing


def main():
    bank = ROOT / 'inspection_body_v6_source_v4'
    spec = read(bank / 'SPEC.json')
    phases = unique_phases(spec)
    original_text = (MEDIA / 'render_v3.py').read_text(encoding='utf-8-sig')
    derived_text = (OWN / 'render_missing_first_v1.py').read_text()
    original, derived = ast.parse(original_text), ast.parse(derived_text)
    original_functions, derived_functions = functions(original), functions(derived)
    require(set(original_functions) == set(derived_functions), 'Unexpected renderer function inventory change')
    protected = [name for name in original_functions if name != 'main']
    for name in protected:
        require(dump(original_functions[name]) == dump(derived_functions[name]), 'Protected native function changed: ' + name)
    original_branch = next(node for node in ast.walk(original_functions['main']) if is_capture_branch(node))
    derived_branch = next(node for node in ast.walk(derived_functions['main']) if is_capture_branch(node))
    require(dump(original_branch) == dump(derived_branch), 'Original reused/new/pending image branches changed')

    # Remove only documented timing expressions and the one stricter exact-bank
    # refusal. The preflight and finalization must then be identical AST nodes.
    def is_addition(node):
        if isinstance(node, ast.Assign):
            return any(isinstance(target, ast.Name) and target.id == 'native_started' for target in node.targets)
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            call = node.value
            if isinstance(call.func, ast.Name) and call.func.id == 'print' and call.args:
                return isinstance(call.args[0], ast.Constant) and str(call.args[0].value).startswith('R39 stage')
            if isinstance(call.func, ast.Name) and call.func.id == 'require' and len(call.args) > 1:
                return isinstance(call.args[1], ast.Constant) and str(call.args[1].value).startswith('Inspection missing-first derivative')
        return False

    class StripTiming(ast.NodeTransformer):
        def generic_visit(self, node):
            if is_addition(node):
                return None
            return super().generic_visit(node)

    old_main = ast.parse(ast.unparse(original_functions['main'])).body[0]
    new_main = StripTiming().visit(ast.parse(ast.unparse(derived_functions['main'])).body[0])
    old_pre = ast.parse(ast.unparse(old_main)).body[0]
    new_pre = ast.parse(ast.unparse(new_main)).body[0]
    old_try = next(node for node in old_pre.body if isinstance(node, ast.Try))
    new_try = next(node for node in new_pre.body if isinstance(node, ast.Try))
    def capture_start(nodes):
        return next(index for index, node in enumerate(nodes) if isinstance(node, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == 'all_views' for t in node.targets))
    old_try.body = old_try.body[:capture_start(old_try.body)]
    new_try.body = new_try.body[:capture_start(new_try.body)]
    require(dump(old_pre) == dump(new_pre), 'Original native preflight/lock/refusal/finally changed')
    old_tail = original_text[original_text.index('        verify_bank(args.bank)\n', original_text.index('        all_views = {}\n')):]
    new_tail = derived_text[derived_text.index('        verify_bank(args.bank)\n', derived_text.index('        all_views = {view:')):]
    require(old_tail == new_tail, 'Original final source verification/result/exception cleanup changed')

    # Execute only the actual snapshot and selection expressions; no Blender
    # import, dummy native pixel approval or subprocess is used in these tests.
    main_ast = derived_functions['main']
    snapshot = next(node for node in ast.walk(main_ast) if isinstance(node, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == 'existing_at_start' for t in node.targets))
    selected = next(node for node in ast.walk(main_ast) if isinstance(node, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == 'initially_existing' for t in node.targets))
    selection_if = next(node for node in ast.walk(main_ast) if isinstance(node, ast.If)
                        and isinstance(node.test, ast.Compare)
                        and isinstance(node.test.left, ast.Name) and node.test.left.id == 'initially_existing')
    view_order = list(spec['views'])
    all_slots = {(view, index) for view in view_order for index in range(len(phases))}
    actual_existing = {(view, index) for view, index in all_slots
                       if (bank / view / 'receipts' / f'{index:04d}.json').exists()}
    require(len(actual_existing) == 120, 'Original inspection baseline changed since authorized derivative preparation')
    cases = {
        'actual120_existing': actual_existing,
        'after15_more_rear': actual_existing | {('rear_quarter', index) for index in range(51, 66)},
        'all207_existing': all_slots,
        'empty_bank_schedule_only': set()}
    observed = {}
    for name, existing in cases.items():
        dynamic_existing = set(existing)
        env = {'bank': ReceiptPath([], dynamic_existing), 'cameras': dict.fromkeys(view_order), 'phases': phases, 'range': range, 'len': len}
        exec(compile(ast.Module(body=[snapshot], type_ignores=[]), '<actual snapshot expression>', 'exec'), env)
        order = []
        for capture_pass in ('missing', 'existing'):
            for view in view_order:
                for index, phase in enumerate(phases):
                    env.update(capture_pass=capture_pass, view=view, index=index)
                    exec(compile(ast.Module(body=[selected], type_ignores=[]), '<actual initial classification>', 'exec'), env)
                    skip = eval(compile(ast.Expression(selection_if.test), '<actual skip expression>', 'eval'), env)
                    if not skip:
                        order.append((capture_pass, view, index, phase))
                        dynamic_existing.add((view, index))
        expected = [(capture_pass, view, index, phase)
                    for capture_pass in ('missing', 'existing') for view in view_order
                    for index, phase in enumerate(phases)
                    if ((view, index) in existing) == (capture_pass == 'existing')]
        require(order == expected and len(order) == 207 and len({(r[1], r[2]) for r in order}) == 207,
                'Incorrect scheduling, duplicates, dropped phase or newly written receipt reclassification')
        observed[name] = {'missing': sum(row[0] == 'missing' for row in order),
            'existing': sum(row[0] == 'existing' for row in order), 'each_slot_exactly_once': True,
            'first_three': order[:3], 'last_three': order[-3:]}
        if name == 'actual120_existing':
            require(order[:18] == [('missing', 'rear_quarter', index, phases[index]) for index in range(51, 69)], 'Missing rear is not first')
            require(order[18:87] == [('missing', 'right_side', index, phase) for index, phase in enumerate(phases)], 'Missing side is not before reused front')
    # The wrapper continues to use the exact independently cleared monitor,
    # resource gate and pass predicate; no additional process implementation.
    launcher_old = functions(ast.parse((MEDIA / 'guarded_dispatch_r1/run_media_v3.py').read_text()))['main']
    launcher_new = functions(ast.parse((OWN / 'run_missing_first_v2.py').read_text()))['main']
    old_monitor = next(node for node in ast.walk(launcher_old) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'monitor_owned')
    new_monitor = next(node for node in ast.walk(launcher_new) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'monitor_owned')
    require(dump(old_monitor) == dump(new_monitor), 'Retained handle monitor configuration changed')
    for identifier in ('post_validation_gate', 'resource_passed'):
        a = [dump(node) for node in ast.walk(launcher_old) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == identifier]
        b = [dump(node) for node in ast.walk(launcher_new) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == identifier]
        require(a == b, 'Resource policy call changed: ' + identifier)
    test = {'status': 'TARGETED OFFLINE CHECKS PASS; NOT NATIVE/PIXEL APPROVAL',
        'protected_functions_identical': protected, 'original_image_branches_ast_identical': True,
        'original_preflight_and_final_source_checks_identical_except_declared_timing_and_stricter_bank_guard': True,
        'retained_process_monitor_and_resource_calls_identical': True, 'scheduling_cases': observed,
        'source_unique_phases': len(phases), 'final_output_frames': len(spec['frames']),
        'no_native_launches': True, 'no_actor_writes': True, 'no_pixel_cache': True}
    # Validate relocation through real imports, without calling main or creating
    # any Windows/process/native object. Function AST equality alone missed V1.
    import importlib.util
    launcher_spec = importlib.util.spec_from_file_location('r39_missing_first_import_only', OWN / 'run_missing_first_v2.py')
    launcher = importlib.util.module_from_spec(launcher_spec)
    launcher_spec.loader.exec_module(launcher)
    expected_gate = MEDIA / 'guarded_dispatch_r1/launch_gate_media_v3.py'
    expected_monitor = MEDIA.parents[0] / 'cloth_pipeline/dispatch_v5/owned_process.py'
    require(Path(sys.modules['launch_gate_media_v3'].__file__).resolve() == expected_gate.resolve(), 'Gate import resolves to an unexpected file')
    require(Path(sys.modules['owned_process'].__file__).resolve() == expected_monitor.resolve(), 'Owned process import resolves to an unexpected file')
    require(launcher.OWN.resolve() == (MEDIA / 'guarded_dispatch_r1').resolve(), 'Original dispatcher directory lost')
    test['real_import_only_check'] = {'status': 'PASS; no main/native/process creation',
        'gate_path': str(expected_gate), 'gate_sha256': sha(expected_gate),
        'monitor_path': str(expected_monitor), 'monitor_sha256': sha(expected_monitor)}
    write_new(OWN / 'TEST_RECEIPT.json', test)
    inputs = {str(path): sha(path) for path in OWN.iterdir() if path.is_file() and path.name != 'FREEZE.json'}
    inputs[str(MEDIA / 'inspection_missing_first_v1/FREEZE.json')] = sha(MEDIA / 'inspection_missing_first_v1/FREEZE.json')
    for path in [MEDIA / 'render_v3.py', MEDIA / 'common.py', MEDIA / 'pixel_guard.py', MEDIA / 'package.py',
                 MEDIA / 'overview_v2/build.py', MEDIA / 'guarded_dispatch_r1/run_media_v3.py',
                 MEDIA / 'guarded_dispatch_r1/FREEZE_V3.json', bank / 'SPEC.json', bank / 'INTENT.json', bank / 'FREEZE.json']:
        inputs[str(path)] = sha(path)
    for view, index in sorted(actual_existing):
        for path in [bank / view / 'frames' / f'{index:04d}.png', bank / view / 'receipts' / f'{index:04d}.json']:
            inputs[str(path)] = sha(path)
    freeze = {'status': 'FROZEN OFFLINE INSPECTION MISSING-FIRST DERIVATIVE; PEER REVIEW/ROOT GRANT REQUIRED',
        'inputs': inputs, 'original_bank_freeze_sha256': sha(bank / 'FREEZE.json'),
        'original_intent_sha256': sha(bank / 'INTENT.json'), 'original_renderer_sha256': sha(MEDIA / 'render_v3.py'),
        'baseline_existing_pngs': 120, 'expected_missing_rear': 18, 'expected_missing_side': 69,
        'startup_gib': 5.5, 'sustained_seconds': 15, 'live_reserve_gib': 2, 'native_bound_seconds': 900,
        'native_launches': 0, 'source_writes': 0, 'decoder_skipping_cache': False,
        'completion_limit': 'Native RENDER.json only after original checks for all207 PNGs; review completion only after original package and overview validate every final decoded frame.'}
    write_new(OWN / 'FREEZE.json', freeze)
    print(json.dumps(test, indent=2))
    print('Derivative FREEZE sha256:', sha(OWN / 'FREEZE.json'))


if __name__ == '__main__':
    main()
