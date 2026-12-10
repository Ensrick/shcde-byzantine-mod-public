"""Offline sequence and receipt checks for the bounded resident coverage probe."""
from contextlib import nullcontext, redirect_stderr
from io import StringIO
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

from catalogue_slice_probe import GPU_NAME, parse_native_sequence
from ordinary_profiles import (PHASE2_FILM_HISTORY, PHASE2_HISTORY_ROLE, PHASE2_PREFIX, PHASE2_WARM_PREFIX,
                               phase2_profile_for_actor, profile_for_scope)
from original_facing_group import OriginalFacingGroupPlanner
import phase2_warm_prefix as warm


def schedule(frame, prefix=PHASE2_PREFIX):
    made = object.__new__(OriginalFacingGroupPlanner)
    sizes = {(group, facing): height for f, facing, group, height, _ in prefix if f == frame}
    made.films = tuple(NS(group=group, facing=facing, cases=('component',) * count,
        plan=NS(width=1536, height=sizes.get((group, facing), 1), placements=(('entry', 3, 4),) * count))
        for group, count in enumerate((14, 30, 30)) for facing in range(8))
    return made


def native_log(nonces, *, initialized=True):
    chunks = []
    for index, nonce in enumerate(nonces):
        pipeline = 'All OptiX knobs on default.\nBuffer allocate: __sbt, 1\n' if index == 0 and initialized else ''
        chunks.append(f'CAT_CATALOGUE_FILM_BEGIN {nonce}\n{pipeline}Path tracing on: {GPU_NAME} (OptiX) [device]\n'
                      f'Rendered 64 samples in 0.5 seconds\nCAT_CATALOGUE_FILM_END {nonce}\n')
    return ''.join(chunks).encode()


class WarmPrefixTests(unittest.TestCase):
    def test_role_binds_exact_prefix_and_preserves_single_arm(self):
        role = PHASE2_WARM_PREFIX
        hold = dict(phase2Coverage=role.name, qualificationScope=role.qualification,
            sameFilmScope=role.films, cyclesConcurrentStatesFactor='0.25',
            ordinaryDiagnosticOwner=dict(schema=role.owner_schema))
        scope = dict(schema=role.scope_schema, selection=role.selection, owner=hold['ordinaryDiagnosticOwner'])
        role.validate_hold(hold, scope, Path.cwd())
        self.assertIs(profile_for_scope(scope), role)
        self.assertIs(phase2_profile_for_actor(hold, role.name), role)
        self.assertEqual(role.arms, ('warm-prefix',))
        self.assertEqual(role.limits['workerSeconds'], 300)
        self.assertEqual(role.films['maximumContexts'], 30)
        self.assertEqual(role.qualification['renderJobs'], 11)
        self.assertEqual(role.worker_args(dict(out=Path('numeric'), scratch=Path('scratch')),
            'f' * 40, 'warm-prefix')[-2:], ('--phase2-coverage', role.name))
        for key in ('qualificationScope', 'sameFilmScope'):
            scope_record = {**hold[key], 'prefix': hold[key]['prefix'][1:]}
            with self.assertRaises(RuntimeError):
                phase2_profile_for_actor({**hold, key:scope_record}, role.name)

    def test_selection_keeps_original_order_and_rejects_layout_change(self):
        observed = []
        for frame in range(3):
            prepared = schedule(frame)
            for film in warm.select_prefix(frame, prepared):
                self.assertIs(film, prepared.films[8*film.group + film.facing])
                observed.append((frame, film.facing, film.group, film.plan.height, len(film.cases)))
        self.assertEqual(tuple(observed), PHASE2_PREFIX)
        prepared = schedule(2)
        prepared.films[6].plan.height -= 1
        with self.assertRaisesRegex(RuntimeError, 'sizing changed'):
            warm.select_prefix(2, prepared)
        prepared.films = prepared.films[::-1]
        with self.assertRaisesRegex(RuntimeError, 'native group/facing order'):
            warm.select_prefix(2, prepared)

    def test_native_log_requires_sampling_once_for_every_exact_marker(self):
        nonces = tuple(f'123-{400+index}' for index in range(11))
        raw = native_log(nonces)
        rows = parse_native_sequence(raw, 'device', nonces)
        self.assertEqual([row['nonce'] for row in rows], list(nonces))
        self.assertEqual([row['pipeline_evidence_in_current'] for row in rows], [True]+[False]*10)
        invalid = (native_log(nonces[1:]), raw+native_log(('123-420',)),
            raw.replace(b'Rendered 64', b'Rendered 32', 1),
            native_log(nonces, initialized=False),
            raw.replace(b'CAT_CATALOGUE_FILM_END 123-400', b'CAT_CATALOGUE_FILM_END 123-401'))
        for log in invalid:
            with self.assertRaises(RuntimeError):
                parse_native_sequence(log, 'device', nonces)
        with self.assertRaises(RuntimeError):
            parse_native_sequence(raw, 'dev2', nonces)

    def test_full_history_is_explicit_and_replays_all_original_films(self):
        role = PHASE2_HISTORY_ROLE
        hold = dict(phase2Coverage=role.name, qualificationScope=role.qualification,
                    sameFilmScope=role.films, ordinaryDiagnosticOwner=dict(schema=role.owner_schema))
        self.assertIs(phase2_profile_for_actor(hold, role.name), role)
        self.assertEqual(role.qualification['renderJobs'], 55)
        self.assertEqual(role.limits, PHASE2_WARM_PREFIX.limits)
        observed = []
        for frame, count in ((0, 24), (1, 24), (2, 7)):
            selected = warm.select_prefix(frame, schedule(frame, PHASE2_FILM_HISTORY), PHASE2_FILM_HISTORY)
            self.assertEqual(len(selected), count)
            observed.extend((frame, film.facing, film.group, film.plan.height, len(film.cases))
                            for film in selected)
        self.assertEqual(tuple(observed), PHASE2_FILM_HISTORY)
        self.assertEqual(observed[-1], (2, 6, 0, 1034, 14))
        nonces = tuple(f'123-{400+index}' for index in range(55))
        raw = native_log(nonces)
        self.assertEqual(len(parse_native_sequence(raw, 'device', nonces, expected_count=55)), 55)
        with self.assertRaises(RuntimeError):
            parse_native_sequence(raw, 'device', nonces)
        with self.assertRaises(RuntimeError):
            parse_native_sequence(raw, 'device', nonces[:-1], expected_count=55)

    def test_target_owned_job_records_an_observed_blank_without_faking_packets(self):
        film = schedule(2).films[6]
        observer = NS(record=None)
        owner = NS(record={'last_job':dict(sequence=1, extent=(1536, 1034), render_calls=1,
            finish_calls=1, outer_session_handle=4)})

        def observe(fields):
            observer.record = fields

        observer.observe = observe

        def render(*args, field_observer):
            field_observer({'fullFilmPositiveAlpha': 0})
            raise RuntimeError('Empty native pbr2x component: target')

        cap = NS(phase=2, s=NS(view_layers=[None]), _stage_pool=lambda group: None, _render_arm=render)
        bpy = NS(context=NS(temp_override=lambda **_: nullcontext()))
        jobs, admission = [], []
        with redirect_stderr(StringIO()) as log:
            warm._render_film(cap, bpy, owner, film, {}, jobs, lambda: admission.append(True), observer)
        self.assertEqual(admission, [True])
        self.assertEqual(len(log.getvalue().splitlines()), 2)
        self.assertEqual(jobs[0]['readback'], owner.record['last_job'])
        self.assertEqual(jobs[0]['blankComponent'], 'Empty native pbr2x component: target')
        self.assertNotIn('timing', jobs[0])

    def test_all_phases_use_one_owner_and_observe_only_last_film(self):
        cap = NS(phase=0, item={'action':'lance_walk'})
        expected = []

        class Owner:
            def __init__(self, cap, mode, guard, entry):
                self.record = {}
                self.transitions = self.calls = 0
                self.closed = False
                cap.owner = self

            def __enter__(self):
                expected.append('open')
                return self

            def __exit__(self, *_):
                expected.append('close')
                self.closed = True

        def snapshot(frame):
            expected.append(('snapshot', frame))
            cap.owner.transitions += 1
            cap.phase = frame

        def render(cap, bpy, owner, film, boxes, jobs, before, observer):
            if not jobs:
                before()
            jobs.append((cap.phase, film.group, film.facing))
            owner.calls += 1
            if observer is not None:
                expected.append('observe')
                observer.record = {'complete':True}

        cap.snapshot = snapshot
        report = {}
        with patch.object(warm, 'ActionPoolReadback', Owner), \
             patch.object(warm, 'staged_phase', lambda cap, _, prefix: nullcontext((
                 {}, warm.select_prefix(cap.phase, schedule(cap.phase, prefix), prefix)))), \
             patch.object(warm, '_check_source'), patch.object(warm, 'current_observer', lambda *_: NS(record=None)), \
             patch.object(warm, '_render_film', render):
            warm.run_warm_prefix(cap, None, None, PHASE2_WARM_PREFIX.qualification,
                None, None, lambda *_: None, None, report, wait_gpu_entry=lambda *_: expected.append('admit'))
        self.assertEqual(expected, ['open', 'admit', ('snapshot',1), ('snapshot',2), 'observe', 'close'])
        self.assertEqual(report['jobs'], [(f,g,a) for f,a,g,_,_ in PHASE2_PREFIX])
        self.assertEqual(report['phase2_coverage']['coverage'], {'complete':True})


if __name__ == '__main__':
    unittest.main()
