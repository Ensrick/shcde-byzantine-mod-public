"""Look check for the ornate mace (gear/NOTES.md): the old and the new mace in the mace rider's hand at the idle
pose (cat_idle, family A, phase 1), rendered as the preview sprites are (Cycles, the Hoplite sprite rig's key,
fill and world light, art/hoplite/sprites/sprite_config.json), in the three-quarter view close up and at game
scale in facings 1 and 3; the B3 grip's enclosure gate (art/tools/grip_enclosure.py) on both; the crossings of
both maces with the rider and with the horse and its caparison over the whole idle.

Run from the repository root (one headless Blender at below-normal priority), then compose the still:
  pwsh -File art/cataphract/gear/run_blender.ps1 -Blend art/outfits/outfit_cataphract.blend \
       -Script art/cataphract/gear/mace_look.py -Tag look
  py -3 art/cataphract/gear/mace_sheet.py
Modes (-ScriptArgs): look (default); tune (roughness trials and the decimation check, into _scratch/ only);
melee and deaths (the new mace's crossings over cataphract-helper's melee and deaths, numbers only; each needs
its own process, since those builders make their own scene).
"""

import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

GEAR = Path(__file__).resolve().parent
B3 = GEAR.parent / "b3"
REPO = GEAR.parents[2]
sys.path[:0] = [str(B3), str(B3 / "melee"), str(B3 / "deaths"), str(GEAR), str(REPO / "art" / "hoplite" / "sprites"),
                str(REPO / "art" / "tools")]
MODES = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["look"]
MODE = MODES[0] if MODES else "look"
if MODE == "melee":
    import cat_melee as cm  # noqa: E402  (before cat_common's own import settles the paths)
elif MODE == "deaths":
    import cat_deaths as cd  # noqa: E402
import cat_common as cc  # noqa: E402
import cat_gear as cg  # noqa: E402
import grip_enclosure as ge  # noqa: E402
import render_sprites as rs  # noqa: E402

br, bm, hc = cc.br, cc.bm, cc.hc
SCRATCH = GEAR / "_scratch"
WORK = SCRATCH / "look"
hc.WORK = SCRATCH / "_work"                 # (cat_common and the builders point it at their own folders)
DATA = GEAR / "data"
CFG = json.loads((REPO / "art" / "hoplite" / "sprites" / "sprite_config.json").read_text(encoding="utf-8"))
SAMPLES = 64
PPM_CLOSE = 450.0
CLOSE_DIR = Vector(hc.THREE_Q_DIR)


def lights():
    rs.setup_render(CFG, SAMPLES)
    rs.setup_lights(CFG, CFG["lighting"]["preset"])
    bpy.context.scene.render.film_transparent = True


def aim(name, direction, pts, ppm, margin=0.06):
    """An orthographic camera along `direction` framing the points `pts` (world) at `ppm` pixels per metre."""
    cam = hc.gk.aim_camera(hc.gk.ensure_camera(name), (0.0, 0.0, 1.0), direction, 3.0)
    bpy.context.view_layer.update()
    m = cam.matrix_world.to_3x3()
    right, up = np.array(m.col[0]), np.array(m.col[1])
    u, v = pts @ right, pts @ up
    b = [u.min() - margin, u.max() + margin, v.min() - margin, v.max() + margin]
    w = int(math.ceil((b[1] - b[0]) * ppm / 2) * 2)
    h = int(math.ceil((b[3] - b[2]) * ppm / 2) * 2)
    target = Vector(right * 0.5 * (b[0] + b[1]) + up * 0.5 * (b[2] + b[3]))
    hc.gk.aim_camera(cam, target, direction, max(w, h) / ppm)
    bpy.context.view_layer.update()
    return cam, (w, h)


def points(objs):
    return np.vstack([hc.ac.world_mesh(o)[0] for o in objs if not o.hide_render])


def crossings_of(st, mace, pose):
    """The mace against the rider (the fist on its grip left out) and against the horse and its caparison."""
    grip = (pose.m["hand_r"] @ st.sock_r).translation
    return {"rider": cc.crossings([mace], bm.tree_away(st.body, grip, 0.12)),
            "horse": cc.crossings([mace], cc.tree_of([st.sc.horse_mesh, st.barding]))}


def fist_gate(st, mace):
    arms = bpy.data.objects["Male_Peasant_Arms"]
    rep = ge.check_enclosure(st.sc.rig, arms, mace, side="r", grip_center_local_m=(0.0, 0.0, cc.MACE_GRIP))
    return {"pass": rep["passes_enclosure_gate"],
            "failed": [k for k, v in rep["criteria"].items() if not v],
            "palm_gap_mm": round(rep["palm"]["palmar_gap_m"] * 1000, 2),
            "palm_overlap_mm": round(rep["palm"]["overlap_m"] * 1000, 2),
            "finger_overlap_mm": {d: round(e["overlap_m"] * 1000, 2) for d, e in rep["digits"].items()},
            "coverage_deg": round(rep["coverage"]["palm_and_fingers_deg"], 1),
            "knuckle_row_deg": round(rep["knuckle_axis_error_deg"], 2),
            "shaft_radius_mm_flat_vertex": [round(rep["shaft"]["flat_radius_m"] * 1000, 2),
                                            round(rep["shaft"]["vertex_radius_m"] * 1000, 2)],
            "summary": ge.summary_lines(rep)}


def idle_scene():
    import cat_idle as ci
    st = cc.Stage()
    st.load_calibration()
    frames = [f for f in ci.idle_frames(st) if f["fam"] == "A"]
    new = cg.ornate_mace("Cataphract_Mace_Ornate")
    new.parent = st.sc.tt
    return st, frames, new


def show(st, f, new, which):
    st.show("Idle", f["frame"], f["pose"], f["props"])
    new.matrix_basis = f["props"]["weapon"]
    st.mace.hide_render = which != "old"
    new.hide_render = which != "new"
    bpy.context.view_layer.update()


def render_set(st, f, new, variants, tag, props=None):
    """Every variant (a name and a callable that sets the scene) in the three views, one camera per view framing
    all of them (the close-up frames the upper body and `props`, the maces). Returns {view: {"paths": [...],
    "size": [w, h], "px_per_m": ppm}}."""
    sc = st.sc
    props = props or [st.mace, new]
    out = {}
    WORK.mkdir(parents=True, exist_ok=True)
    views = (("3q", CLOSE_DIR, PPM_CLOSE, 0.0), ("g1", Vector(hc.GAME_DIR), hc.GAME_PPM, hc.facing_turn(1)),
             ("g3", Vector(hc.GAME_DIR), hc.GAME_PPM, hc.facing_turn(3)))
    for view, direction, ppm, turn in views:
        sc.tt.rotation_euler.z = turn
        pts = []
        for _name, setup in variants:
            setup()
            if view == "3q":        # close up: the rider's upper body and the mace
                pts.append(points(props))
                pose = f["pose"]
                pts.append(np.array([list(sc.tt.matrix_world @ pose.head(n)) for n in ("Head", "spine_01", "hand_l")]))
            else:
                pts.append(points([o for o in st.objects() + props if o.type == "MESH"]))
        cam, size = aim(f"Mace_Look_{view}", direction, np.vstack(pts), ppm, 0.10 if view == "3q" else 0.05)
        paths = []
        for name, setup in variants:
            setup()
            path = WORK / f"{tag}_{name}_{view}.png"
            hc.gk.render_png(cam, path, size)
            paths.append(str(path))
        out[view] = {"paths": paths, "size": list(size), "px_per_m": ppm}
    sc.tt.rotation_euler.z = 0.0
    bpy.context.view_layer.update()
    return out


def look():
    t0 = time.time()
    st, frames, new = idle_scene()
    f = frames[0]
    lights()
    checks = {"pose": "cat_idle.idle_frames, family A, phase 1 (the mace carried at the right hip)"}
    for which, mace in (("old", st.mace), ("new", new)):
        show(st, f, new, which)
        checks[f"{which}_fist_gate"] = fist_gate(st, mace)
        per_phase = []
        for g in frames:
            show(st, g, new, which)
            per_phase.append(crossings_of(st, mace, g["pose"]))
        checks[f"{which}_crossings_per_idle_phase"] = per_phase
        checks[f"{which}_crossings_max"] = {k: max(p[k] for p in per_phase) for k in ("rider", "horse")}
        print("## gate", which, json.dumps({k: v for k, v in checks[f"{which}_fist_gate"].items() if k != "summary"}))
        for line in checks[f"{which}_fist_gate"]["summary"]:
            print("##   ", line)
        print("## crossings", which, checks[f"{which}_crossings_max"])
    mat = new.data.materials[0]
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    checks["new_material"] = {"metallic": round(bsdf.inputs["Metallic"].default_value, 3),
                              "roughness": round(bsdf.inputs["Roughness"].default_value, 3)}
    checks["new_mesh"] = {"vertices": len(new.data.vertices), "triangles": sum(len(p.vertices) - 2 for p in new.data.polygons)}
    variants = [("old", lambda: show(st, f, new, "old")), ("new", lambda: show(st, f, new, "new"))]
    views = render_set(st, f, new, variants, "look")
    prepared = json.loads((cg.MACE_FILE.with_suffix(".json")).read_text(encoding="utf-8"))
    manifest = {"views": views, "variants": [n for n, _s in variants], "checks": checks,
                "prepared": {k: prepared[k] for k in ("source", "overall_length_m", "scale", "grip_after",
                                                      "grip_rounding_largest_move_mm", "prepared_mesh", "source_mesh",
                                                      "head_radius_m", "material")},
                "render": {"engine": "CYCLES", "samples": SAMPLES, "lighting": CFG["lighting"]["preset"],
                           "close_px_per_m": PPM_CLOSE, "game_px_per_m": hc.GAME_PPM}}
    (WORK / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "mace_check.json").write_text(json.dumps({k: v for k, v in manifest.items() if k != "views"}, indent=1),
                                          encoding="utf-8")
    print("## done", round(time.time() - t0, 1), "s")


def tune():
    """Roughness trials for the new mace and the decimation check (full against decimated at game scale)."""
    st, frames, new = idle_scene()
    f = frames[0]
    lights()
    bsdf = new.data.materials[0].node_tree.nodes.get("Principled BSDF")
    prepared = bsdf.inputs["Roughness"].default_value
    trials = [0.25, 0.35, 0.45]

    def rough(r):
        def setup():
            show(st, f, new, "new")
            bsdf.inputs["Roughness"].default_value = r
        return setup
    variants = [("old", lambda: show(st, f, new, "old"))] + [(f"r{int(r * 100):02d}", rough(r)) for r in trials]
    views = render_set(st, f, new, variants, "tune")
    bsdf.inputs["Roughness"].default_value = prepared
    # the decimation: the full model in the same place, the same views at game scale
    full_file = cg.MACE_FILE.with_name("ornate_mace_full.blend")
    with bpy.data.libraries.load(str(full_file), link=False) as (src, dst):
        dst.meshes = list(src.meshes)
    full = bpy.data.objects.new("Cataphract_Mace_Full", dst.meshes[0])
    bpy.context.scene.collection.objects.link(full)
    full.parent = st.sc.tt
    full.hide_render = True

    def use(obj):
        def setup():
            show(st, f, new, "new")
            new.hide_render = obj is not new
            full.hide_render = obj is not full
            full.matrix_basis = f["props"]["weapon"]
        return setup
    dec = render_set(st, f, new, [("decimated", use(new)), ("full", use(full))], "decimation", props=[new, full])
    diff = {}
    for view in ("g1", "g3", "3q"):
        a, b = (np.array(bpy.data.images.load(p, check_existing=False).pixels[:]).reshape(-1, 4)
                for p in dec[view]["paths"])
        d = np.abs(a - b).max(axis=1)
        diff[view] = {"max_channel_diff_0_255": round(float(d.max()) * 255, 1),
                      "pixels_over_8_of_255": int((d > 8 / 255).sum()), "pixels": int(len(d))}
    print("## decimation diff", json.dumps(diff))
    (WORK / "tune.json").write_text(json.dumps({"roughness": views, "decimation": dec, "diff": diff}, indent=1),
                                    encoding="utf-8")


def record(key, value):
    """Add a result to data/mace_check.json (written by look)."""
    path = DATA / "mace_check.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    data[key] = value
    DATA.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1), encoding="utf-8")


def melee():
    """The new mace over the melee's 18 phases (family A): its crossings with the rider and the horse."""
    me = cm.Melee()
    fr = me.solve_arms(me.frames("A"))
    cm.props(me, fr)
    st = me.st
    new = cg.ornate_mace("Cataphract_Mace_Ornate")
    new.parent = st.sc.tt
    out = []
    for f in fr:
        st.show("Idle", f["frame"], f["pose"], f["props"])
        new.matrix_basis = f["weapon"]
        bpy.context.view_layer.update()
        out.append({"p": f["p"], "new": crossings_of(st, new, f["pose"]), "old": crossings_of(st, st.mace, f["pose"])})
    print("## melee crossings", json.dumps(out))
    record("melee_family_A_crossings", {"per_phase": out,
                                        "new_max": {k: max(r["new"][k] for r in out) for k in ("rider", "horse")},
                                        "old_max": {k: max(r["old"][k] for r in out) for k in ("rider", "horse")}})
    return out


def deaths():
    """The new mace over both deaths (held, then falling and lying): its crossings with the rider and the horse."""
    dt = cd.Deaths()
    st = dt.st
    new = cg.ornate_mace("Cataphract_Mace_Ornate")
    new.parent = st.sc.tt
    out = {}
    for blk in "AB":
        rows = []
        for f in dt.build(blk):
            dt.show(f)
            new.matrix_basis = f["mace"]
            bpy.context.view_layer.update()
            held = f["p"] <= cd.FALL[blk]["mace_go"]
            ht = cc.tree_of([st.sc.horse_mesh, st.barding])
            rider = (bm.tree_away(st.body, (f["pose"].m["hand_r"] @ st.sock_r).translation, 0.12) if held
                     else cc.tree_of(st.body))
            rows.append({"p": f["p"], "new": {"rider": cc.crossings([new], rider), "horse": cc.crossings([new], ht)},
                         "lowest_above_ground_m": round(dt.lowest([new]) - hc.GROUND_Z, 3)})
        out[blk] = rows
    print("## deaths crossings", json.dumps(out))
    record("deaths_crossings", {"per_phase": out,
                                "new_max": {b: {k: max(r["new"][k] for r in rows) for k in ("rider", "horse")}
                                            for b, rows in out.items()},
                                "note": "the deaths' drop still rests the mace on the old mace's points; once "
                                        "cat_common.build_mace returns the ornate mace it uses the new one's"})
    return out


if MODE == "look":
    look()
elif MODE == "tune":
    tune()
elif MODE == "melee":
    melee()
elif MODE == "deaths":
    deaths()
else:
    raise SystemExit(f"mace_look.py: mode {MODE!r}? (look, tune, melee, deaths)")
