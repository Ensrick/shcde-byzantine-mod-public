"""Retain one action owner through a fixed history of the affected film."""
from contextlib import contextmanager
import os
import sys
import time

from action_readback import ActionPoolReadback
from native_scale_probe import PixelScale
from ordinary_profiles import PHASE2_FILM_HISTORY, PHASE2_HISTORY_ROLE, PHASE2_PREFIX, PHASE2_WARM_PREFIX, exact, need
from original_depth14_control import _restore_current
from phase2_coverage import ACTION, FRAME, _check_source, current_film, current_observer, original_schedule


def select_prefix(frame, schedule, prefix=PHASE2_PREFIX):
    films = schedule.films
    order = tuple((group, facing) for group in range(3) for facing in range(8))
    need(tuple((film.group, film.facing) for film in films) == order,
         "Complete native group/facing order required before selecting the warm prefix")
    rows = [row for row in prefix if row[0] == frame]
    need(rows, "Warm prefix only observes source frames 0, 1 and 2")
    selected = []
    for _, facing, group, height, count in rows:
        film = films[8 * group + facing]
        plan = film.plan
        need((plan.width, plan.height, len(plan.placements), len(film.cases)) == (1536, height, count, count),
             f"Native sizing changed at source frame {frame}, group {group}, facing {facing}")
        selected.append(film)
    if frame == FRAME:
        need(selected[-1] is current_film(schedule), "The exact affected film must end the prefix")
    return tuple(selected)


@contextmanager
def staged_phase(cap, report, prefix):
    camera = PixelScale(cap)
    saved = None
    muted = cap.fields.mute
    try:
        cap.restore_single()
        camera.set(2)
        boxes, schedule = original_schedule(cap)
        selected = select_prefix(cap.phase, schedule, prefix)
        saved = cap._field_layout()
        yield boxes, selected
    finally:
        try:
            cap._set_pool_visibility()
        finally:
            try:
                for mesh, colors, _ in cap.tile_geometry.values():
                    for index, material in enumerate(colors):
                        mesh.materials[index] = material
            finally:
                try:
                    cap.fields.mute = muted
                finally:
                    _restore_current(cap, saved, camera, report)


def _render_film(cap, bpy, owner, film, boxes, jobs, before_first, observer=None):
    plan = film.plan
    group = [entry for entry, _, _ in plan.placements]
    cap._stage_pool(group)
    active = {entry: index for index, entry in enumerate(group)}
    if not jobs:
        before_first()
    nonce = f"{os.getpid()}-{time.time_ns()}"
    row = dict(frame=cap.phase, facing=film.facing, group=film.group, extent=[plan.width, plan.height],
               contexts=len(group), nonce=nonce)
    jobs.append(row)
    print("CAT_CATALOGUE_FILM_BEGIN " + nonce, file=sys.stderr, flush=True)
    try:
        options = {} if observer is None else dict(field_observer=observer.observe)
        with bpy.context.temp_override(scene=cap.s, view_layer=cap.s.view_layers[0]):
            records, timing = cap._render_arm(plan, boxes, "pbr2x", active, **options)
        need(records.keys() == active.keys() and timing["transport"] == "direct",
             "Warm film did not return the exact original context order")
        records.clear()
        row["timing"] = timing
    except RuntimeError as error:
        # A blank affected tile is a positive observation of the incident.
        # A different failure or an early blank still stops the entire probe.
        if observer is None or observer.record is None or not str(error).startswith("Empty native pbr2x component:"):
            raise
        row["blankComponent"] = str(error)
    finally:
        print("CAT_CATALOGUE_FILM_END " + nonce, file=sys.stderr, flush=True)
    receipt = owner.record["last_job"]
    need(receipt["sequence"] == len(jobs) and receipt["extent"] == (plan.width, plan.height)
         and receipt["render_calls"] == receipt["finish_calls"] == 1
         and type(receipt["outer_session_handle"]) is int and receipt["outer_session_handle"] > 0,
         "Exact owned native render/finish receipt required")
    row["readback"] = receipt


def run_warm_prefix(cap, np, bpy, scope, guard, entry, check, gpu_check, report, *, wait_gpu_entry):
    if cap.phase != 0 or cap.item["action"] != ACTION or "jobs" in report:
        raise ValueError("Exact reviewed native time-ordered warm prefix required")
    if exact(scope, PHASE2_WARM_PREFIX.qualification):
        prefix = PHASE2_PREFIX
    elif exact(scope, PHASE2_HISTORY_ROLE.qualification):
        prefix = PHASE2_FILM_HISTORY
    else:
        raise ValueError("Exact reviewed native time-ordered warm prefix required")
    jobs = report.setdefault("jobs", [])
    observation = report.setdefault("phase2_coverage", dict(transport="direct", cleanup_errors=[]))

    def before_first():
        wait_gpu_entry(check, gpu_check, report.setdefault("phase2_gpu_entry", {}))

    owner = ActionPoolReadback(cap, "pbr2x", guard, entry)
    try:
        with owner:
            for frame in range(FRAME + 1):
                check(f"before_warm_source_frame_{frame}")
                if frame:
                    cap.snapshot(frame)
                with staged_phase(cap, observation, prefix) as (boxes, films):
                    if frame == FRAME:
                        _check_source(cap, before_first)
                    for film in films:
                        target = frame == FRAME and film is films[-1]
                        observer = current_observer(film, boxes, np) if target else None
                        _render_film(cap, bpy, owner, film, boxes, jobs, before_first, observer)
                        if target:
                            need(observer.record is not None, "Detached raw field coverage required")
                            observation.update(coverage=observer.record, layout=list(film.cases))
            check("after_phase2_warm_prefix")
    finally:
        report["phase2_readback_owner"] = owner.record
    need(owner.closed is True and owner.calls == len(jobs) == len(prefix)
         and owner.transitions == FRAME and not observation["cleanup_errors"],
         "Closed bounded prefix with both native pose transitions required")
