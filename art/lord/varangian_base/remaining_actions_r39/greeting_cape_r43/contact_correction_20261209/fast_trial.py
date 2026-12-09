"""Derive the cape contact trial with a sparse cloth clock and a local hem band."""
import argparse
from pathlib import Path

from fast_binding import binding_key_points
import reuse_preparation
import trial

HERE = Path(__file__).resolve().parent
PRIVATE = trial.REPO / '.codex-tmp/lord-greeting-contact-20261209-fast'
CASE = trial.BASE.with_name('cloth_contact2_20261209')
ACTION = 'greeting_cape_r43_contact2'
NATIVE = trial.NATIVE.parent / ACTION
CANDIDATE = NATIVE / f'Lord_R39_{ACTION}_Cape.blend'
WORKER = HERE / 'fast_worker.py'
HEM = HERE / 'HEM_BENDING_PROPOSAL.json'
HEM_SHA = '7d08c959fefb6392af7e2596d251afa1b3d2c6a5c7d247efd6cdf8fe3510763b'


def hem_weights():
    trial.require(trial.sha(HEM) == HEM_SHA, 'Measured hem proposal changed')
    evidence = trial.read(HEM)
    rows = evidence['vertices']
    trial.require(len(rows) == evidence['weighted_vertices'] == 59 and len({index for index, _ in rows}) == 59,
                  'Unexpected local hem vertex domain')
    trial.require(all(0 <= index < 1413 and 0 < weight <= 1 for index, weight in rows)
                  and not ({index for index, _ in rows} & {5, 6, 23, 24, 25, 26, 42, 43}),
                  'Local hem correction touches geometry outside its declared domain')
    return rows


def adapt_solver(source):
    source = trial.replace_once(source, '        for phase in range(phase_count):\n',
                                '        sparse_binding = BINDING_KEY_POINTS(clock, phase_count)\n'
                                '        for phase in range(phase_count):\n')
    source = trial.replace_once(source,
        "            for frame, actor_phase in enumerate(clock):\n"
        "                key.value = float(actor_phase == phase); key.keyframe_insert('value', frame=frame)",
        "            for frame, value in sparse_binding[phase]:\n"
        "                key.value = value; key.keyframe_insert('value', frame=frame)")
    source = trial.replace_once(source, "            key.interpolation = 'LINEAR'\n        coll =",
                                "            key.interpolation = 'LINEAR'\n"
                                "            curve.extrapolation = 'CONSTANT'\n        coll =")
    source = trial.replace_once(source,
        '        cs.vertex_group_mass = pin.name; cs.rest_shape_key = rest_key',
        '        cs.vertex_group_mass = pin.name; cs.rest_shape_key = rest_key\n'
        "        hem = cape.vertex_groups.new(name='R43 local hem bending')\n"
        '        for index, weight in HEM_WEIGHTS:\n'
        "            hem.add([index], weight, 'REPLACE')\n"
        '        cs.vertex_group_bending = hem.name; cs.bending_stiffness_max = .036\n'
        "        c.require(cs.vertex_group_bending == hem.name and abs(cs.bending_stiffness_max-.036) < 1e-8\n"
        "                  and all(abs(hem.weight(i)-w) < 1e-7 for i,w in HEM_WEIGHTS), 'Wrong actual hem bending settings')")
    return trial.replace_once(source, "                                   'actual_settings': actual,", 
        "                                   'sparse_binding_keys': sum(len(points) for points in sparse_binding),\n"
        "                                   'local_hem_bending': {'weighted_vertices': len(HEM_WEIGHTS), 'max': cs.bending_stiffness_max},\n"
        "                                   'actual_settings': actual,")


def configure():
    """Bind all subsequent legacy calls to the separate exact fast trial paths."""
    trial.PRIVATE, trial.CASE, trial.ACTION, trial.NATIVE, trial.CANDIDATE = PRIVATE, CASE, ACTION, NATIVE, CANDIDATE
    original_contract = trial.contract
    original_solver = trial.solve_source

    def make_contract():
        common, contract = original_contract()
        reuse_preparation.install(contract)
        dependencies = contract.dependencies

        def pinned_dependencies():
            files, collars = dependencies()
            for path in (Path(__file__), WORKER, HERE / 'fast_binding.py', HEM):
                files[str(path.resolve())] = trial.sha(path)
            return files, collars

        contract.dependencies = pinned_dependencies
        return common, contract

    trial.contract = make_contract
    trial.solve_source = lambda source: adapt_solver(original_solver(source))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=('solve', 'audit'), required=True)
    args = parser.parse_args()
    configure()
    plan_path = PRIVATE / 'plans' / f'{args.stage}.json'
    trial.require(not plan_path.exists(), 'Preserve frozen fast plan')
    plan_path.parent.mkdir(parents=True, exist_ok=True)
    plan = trial.prepare_plan() if args.stage == 'solve' else trial.audit_plan()
    trial.write_new(plan_path, plan)
    print(f'Frozen fast trial {args.stage}: {plan_path}')


if __name__ == '__main__':
    main()
