"""Look 2's run: Sol's grounded, cadence-matched jog (ISSUES.md S-03) in place of the file's Sentinel_Run, at render
time.

Sol's art/sentinel/jog_candidate/build_double_cadence.py (8f032ca) makes Sentinel_Actions_Double_Cadence.blend from
Sentinel_Actions.blend: a new Sentinel_Run of two grounded walk strides per native run cycle (the walk's legs and
pelvis, the old jog's arms and 55% of its lean), the old airborne jog kept as Sentinel_Run_Original. That run is the
one in the game since 20:56 on 2026-09-27 (45edea2, runtime/units/ART_QA_INSTALL.md), rendered from the file whose
SHA-256 data/look2_run.json keeps. Here its action is appended from Sol's file, read only (neither file is saved),
and the file's own jog renamed out of its way, so unit_sentinel.py's run block ("Sentinel_Run") plays Sol's grounded
jog under look 2's gear. Its keys must be the installed jog's (data/look2_run.json's "motion", a digest of every
key), or install() stops rather than render another jog; run_check.py pin records them from Sol's file.

  import look2_run; look2_run.install()      # (sentinel_gear.dress does this when SENTINEL_LOOK=2)
  look2_run.uninstall()                       # (sentinel_gear.undress)
"""

import hashlib
import json
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PIN = HERE / "data" / "look2_run.json"
ACTION = "Sentinel_Run"
OWN = "Sentinel_Run_Original"            # the file's own jog while Sol's is in (Sol's name for it in his files)
REBUILD = ("& 'C:\\Program Files\\Blender Foundation\\Blender 4.4\\blender.exe' --background -t 2 --factory-startup "
           "--python-exit-code 1 'art/sentinel/Sentinel_Actions.blend' --python "
           "'art/sentinel/jog_candidate/build_double_cadence.py'")
_STATE = {}


def pin():
    return json.loads(PIN.read_text(encoding="utf-8"))


def motion_digest(action):
    """SHA-256 of every key of `action` (path, index, frame, value, interpolation and handles), rounded so a re-save
    of the same keys gives the same digest."""
    rows = []
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    keys = [[round(k.co.x, 4), round(k.co.y, 6), k.interpolation,
                             [round(v, 5) for v in (*k.handle_left, *k.handle_right)]] for k in fc.keyframe_points]
                    rows.append([fc.data_path, fc.array_index, keys])
    rows.sort(key=lambda r: (r[0], r[1]))
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def install():
    """Sol's grounded jog as Sentinel_Run on the open Sentinel_Actions.blend. Returns what changed."""
    if _STATE or bpy.data.objects.get("Shared_Humanoid_CC0_Rig") is None:
        return []
    want = pin()
    jog = REPO / want["source"]
    if not jog.is_file():
        raise SystemExit(f"look 2's run: {want['source']} is missing; rebuild it from the repository root with\n  "
                         f"{REBUILD}")
    own = bpy.data.actions.get(ACTION)
    if own is not None:
        own.name = OWN
        _STATE["own"] = own.name
    with bpy.data.libraries.load(str(jog), link=False) as (src, dst):
        if ACTION not in src.actions:
            raise SystemExit(f"look 2's run: {want['source']} has no {ACTION}")
        dst.actions = [ACTION]
    action = dst.actions[0]
    _STATE["action"] = action.name
    got = motion_digest(action)
    if action.name != ACTION or got != want["motion"]:
        uninstall()
        raise SystemExit(f"look 2's run: {want['source']}'s {ACTION} is not the installed jog (keys {got[:12]}, "
                         f"pinned {want['motion'][:12]}); record it with run_check.py pin once it is approved")
    return [f"{ACTION} (Sol's grounded jog, {want['source']})"]


def uninstall():
    action = bpy.data.actions.get(_STATE.get("action", ""))
    if action is not None:
        bpy.data.actions.remove(action)
    own = bpy.data.actions.get(_STATE.get("own", ""))
    if own is not None:
        own.name = ACTION
    _STATE.clear()
