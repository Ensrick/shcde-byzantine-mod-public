"""Outfit and weapon swaps on Sol's align_by_names, validated through idle, walk and thrust.

  blender --background -t 2 --factory-startup <repo>/art/hoplite/shared_spearman/shared_spearman.blend
          --python build_loadouts.py [-- --no-render]
Reads Sol's attachment_frames.json and out/gear/gear_frames.json; writes out/gear/* only.
"""
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("SHCDE_REPO", Path(__file__).resolve().parents[4]))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "art" / "tools"))
import attachment_nudge as an  # noqa: E402
import attachment_sockets as sockets  # noqa: E402
import gear_kit as gk  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
RENDER = "--no-render" not in ARGS
OUT = HERE / "out" / "gear"
OUT.mkdir(parents=True, exist_ok=True)
T0 = time.time()
SOL_PATH = REPO / "art/shared_humanoid/candidates/attachment_socket_pilot/attachment_frames.json"
GEAR_PATH = OUT / "gear_frames.json"
anatomy = json.loads((REPO / "art/hoplite/shared_spearman/anatomy_map.json").read_text(encoding="utf-8"))
frames = gk.load_frames([SOL_PATH, GEAR_PATH], sockets)
scene = bpy.context.scene
rig = bpy.data.objects[anatomy["rig"]]
O = bpy.data.objects
ACTIONS = [(bpy.data.actions[n], last) for n, last in (
    ("Byzantine_Spear_Guard_Idle", 60), ("Byzantine_Walk_Carry", 32), ("Byzantine_Spear_Underarm_Thrust", 36))]
standing = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
body, arms, legs = O["Male_Peasant_Body"], O["Male_Peasant_Arms"], O["Male_Peasant_Legs"]
BODY = [O[n] for n in ("Male_Peasant_Arms", "Male_Peasant_Body", "Male_Peasant_Legs", "Male_Peasant_Feet",
                       "CC0_Head_Only", "Byzantine_Padded_Sleeve_L", "Byzantine_Padded_Sleeve_R",
                       "Byzantine_Mail_Gorget")]
report = {"blender": bpy.app.version_string, "rig_world_scale": [round(v, 4) for v in rig.matrix_world.to_scale()]}


def log(*a):
    print("##", *a, flush=True)


def deform_digest():
    h = hashlib.sha256()
    names = {b.name for b in rig.data.bones}
    for obj in sorted((o for o in O if o.type == "MESH" and o.parent is rig), key=lambda o: o.name):
        idx = {g.index: g.name for g in obj.vertex_groups}
        for v in obj.data.vertices:
            for g in v.groups:
                if idx[g.group] in names and not obj.name.startswith("Gear_"):
                    h.update(f"{obj.name}{v.index}{idx[g.group]}{g.weight:.7f}".encode())
    return h.hexdigest()


digest0 = deform_digest()
FRAMES = [(0, 0), (0, 30), (1, 8), (1, 20), (2, 12), (2, 17), (2, 21)]
game = gk.game_camera()
quarter = gk.three_quarter_camera()
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.eevee.taa_render_samples = 16
scene.render.film_transparent = False


def render_sheet(tag):
    rows = [[], []]
    d = OUT / tag
    d.mkdir(exist_ok=True)
    for ai, f in FRAMES:
        action = ACTIONS[ai][0]
        gk.play(rig, action, f)
        base = f"{action.name.split('_')[2].lower()}_f{f:02d}"
        rows[0].append((gk.render_png(game, d / f"{base}_game.png", (120, 160)), 3))
        rows[1].append((gk.render_png(quarter, d / f"{base}_3q.png", (330, 400)), 1))
    rig.animation_data_clear()
    for pb in rig.pose.bones:
        pb.matrix_basis = standing[pb.name]
    bpy.context.view_layer.update()
    return gk.contact_sheet(rows, OUT / f"sheet_{tag}.png")


if RENDER:
    render_sheet("approved_reference")
    log(f"approved reference sheet ({time.time() - T0:.0f} s)")

# ------------------------------------------------------------------ new items
gear = bpy.data.collections.new("Gear")
scene.collection.children.link(gear)
axe, mace = gk.build_axe("Gear_Axe", gear), gk.build_mace("Gear_Mace", gear)

t = time.time()
gk.rest_pose(rig, True)
hauberk = gk.shell_garment("Gear_Mail_Hauberk", [body, legs], rig, (0.80, 1.34), collection=gear)
most, worst = gk.transfer_weights(hauberk, [body, legs, arms], "POLYINTERP_NEAREST", 4)
gk.ensure_skinned(hauberk, rig)
mail = bpy.data.materials.get("mail")
if mail:
    hauberk.data.materials.append(mail)
uv = hauberk.data.uv_layers.new(name="UVMap")
for poly in hauberk.data.polygons:
    for li in poly.loop_indices:
        co = hauberk.data.vertices[hauberk.data.loops[li].vertex_index].co
        uv.data[li].uv = (((math.atan2(co.y, co.x) / (2 * math.pi)) % 1.0) * 3.0, (co.z - 0.8) * 3.0)
covered = gk.covered_vertices(body, hauberk, reach=0.04, erode=1)
gk.create_hide_region(body, "torso_under_hauberk", covered)
gk.rest_pose(rig, False)
report["hauberk"] = {"verts": len(hauberk.data.vertices), "faces": len(hauberk.data.polygons),
                     "max_influences": most, "max_weight_sum_error": round(worst, 7),
                     "groups": len(hauberk.vertex_groups), "body_verts_hidden": len(covered),
                     "body_verts_total": len(body.data.vertices), "build_s": round(time.time() - t, 2)}
log("hauberk", report["hauberk"])

ITEMS = {"schema": gk.ITEMS_SCHEMA, "items": {
    "spear": {"object": "Byzantine_Right_Hand_Spear", "kind": "prop", "prop_socket": "spear_main_grip"},
    "axe": {"object": "Gear_Axe", "kind": "prop", "prop_socket": "axe_haft_grip"},
    "mace": {"object": "Gear_Mace", "kind": "prop", "prop_socket": "mace_haft_grip"},
    "shield": {"object": "Byzantine_Left_Forearm_Shield", "kind": "prop", "prop_socket": "shield_strap_center",
               "parts": ["Shield_Leather_Forearm_Band", "Shield_Band_lower_Rivet", "Shield_Band_upper_Rivet"],
               "parts_on": ["left_forearm_shield_strap"]},
    "helmet": {"object": "Byzantine_Fitted_Helmet", "kind": "prop", "prop_socket": "helmet_seat"},
    "quilted_cuirass": {"object": "Byzantine_Quilted_Cuirass", "kind": "skinned"},
    "mail_hauberk": {"object": "Gear_Mail_Hauberk", "kind": "skinned", "hides": ["torso_under_hauberk"]},
}}
BASE = {"schema": gk.LOADOUT_SCHEMA, "unit": "byzantine_spearman", "name": "spearman",
        "frames": ["attachment_frames.json", "gear_frames.json"],
        "slots": {"main_hand": {"item": "spear", "attach": "socket", "socket": "right_palm_shaft_grip"},
                  "off_hand": {"item": "shield", "attach": "socket", "socket": "left_forearm_shield_strap"},
                  "head": {"item": "helmet", "attach": "socket", "socket": "head_helmet_seat"},
                  "torso": {"item": "quilted_cuirass", "attach": "skinned"},
                  "back": None}}


def variant(name, **slots):
    lo = json.loads(json.dumps(BASE))
    lo["name"] = name
    lo["slots"].update(slots)
    return lo


AXE = {"item": "axe", "attach": "socket", "socket": "right_palm_shaft_grip"}
MACE = {"item": "mace", "attach": "socket", "socket": "right_palm_shaft_grip"}
BACK = {"item": "shield", "attach": "socket", "socket": "upper_back_shield_sling"}
LOADOUTS = [
    ("start", BASE),
    ("spear -> axe", variant("axeman", main_hand=AXE)),
    ("axe -> mace; shield forearm -> back", variant("maceman_shield_on_back", main_hand=MACE, off_hand=None, back=BACK)),
    ("shield back -> forearm", variant("maceman", main_hand=MACE)),
    ("helmet off; cuirass off", variant("spearman_bareheaded_unarmoured", head=None, torso=None)),
    ("cuirass -> weight-transferred mail hauberk (Mask hides the body under it)",
     variant("spearman_mail_hauberk", torso={"item": "mail_hauberk", "attach": "skinned"})),
]
(OUT / "items.json").write_text(json.dumps(ITEMS, indent=1))
for _swap, lo in LOADOUTS:
    (OUT / f"loadout_{lo['name']}.json").write_text(json.dumps(lo, indent=1))


def ends(obj):
    zs = [v.co.z for v in obj.data.vertices]
    return zs.index(min(zs)), zs.index(max(zs))


results = {}
for swap, lo in LOADOUTS:
    t = time.time()
    equipped = gk.apply_loadout(rig, lo, ITEMS, frames, anatomy, sockets)       # one call = one swap
    t_apply = time.time() - t
    attached, props, garments = [], [], []
    for slot, spec in lo["slots"].items():
        if not spec:
            continue
        item = ITEMS["items"][spec["item"]]
        obj = equipped[spec["item"]]
        if item["kind"] == "prop":
            body_entry = frames["body_sockets"][spec["socket"]]
            bone = anatomy["roles"][body_entry["bone_role"]]["bone"]
            true_mesh = bpy.data.meshes[obj["gear_true_mesh"]]
            zs = [v.co.z for v in true_mesh.vertices]
            attached.append((obj, body_entry, bone, frames["prop_sockets"][item["prop_socket"]],
                             (zs.index(min(zs)), zs.index(max(zs)))))
            props.append(obj)
            props += [O[p] for p in item.get("parts", []) if not O[p].hide_render]
        else:
            garments.append(obj)
    pairs = [(p, b) for p in props for b in BODY + garments]
    pairs += [(g, b) for g in garments for b in (body, arms, legs, O["Byzantine_Padded_Sleeve_L"],
                                                  O["Byzantine_Padded_Sleeve_R"])]
    pairs += [(a, b) for i, a in enumerate(props) for b in props[i + 1:]
              if not (a.parent is b or b.parent is a or (a.parent and a.parent is b.parent))]
    res = gk.validate_loadout(rig, attached, pairs, ACTIONS, frames, anatomy, sockets, standing)
    res["swap"] = swap
    res["apply_loadout_s"] = round(t_apply, 3)
    res["validate_s"] = round(time.time() - t - t_apply, 1)
    if "mail_hauberk" in equipped:
        g = equipped["mail_hauberk"]
        gk.rest_pose(rig, True)
        rest_co, _ = gk.world_mesh(g)
        body_rest, _ = gk.world_mesh(body)
        gk.rest_pose(rig, False)
        cos, bcos = [], []
        for action, last in ACTIONS:
            gk.play(rig, action)
            for f in range(last + 1):
                scene.frame_set(f)
                cos.append(gk.world_mesh(g)[0])
        rig.animation_data_clear()
        for pb in rig.pose.bones:
            pb.matrix_basis = standing[pb.name]
        bpy.context.view_layer.update()
        res["hauberk_max_edge_strain"] = round(gk.edge_strain(g, rig, rest_co, cos), 4)
    if RENDER:
        res["sheet"] = render_sheet(lo["name"])
    results[lo["name"]] = res
    log(f"{lo['name']} [{swap}]: apply {t_apply * 1000:.0f} ms; drift (mm, deg) "
        f"{ {k: [round(x, 5) for x in v] for k, v in res['drift_mm_deg'].items()} }; "
        f"length m { {k: (v['standing'], v['min'], v['max']) for k, v in res['length_m'].items()} }")
    for key, v in res["pairs"].items():
        peak = [v.get(a.name, [0, None]) for a, _ in ACTIONS]
        if v["standing"] or any(p[0] for p in peak):
            log(f"    {key}: standing {v['standing']} | idle max {peak[0][0]}@f{peak[0][1]} | walk max "
                f"{peak[1][0]}@f{peak[1][1]} | thrust max {peak[2][0]}@f{peak[2][1]}")
    if "hauberk_max_edge_strain" in res:
        log(f"    hauberk max edge strain (armature space, vs rest) {res['hauberk_max_edge_strain']}")

report["deform_weights_unchanged"] = deform_digest() == digest0
report["loadouts"] = results
(OUT / "loadout_report.json").write_text(json.dumps(report, indent=1, default=str))
gk.apply_loadout(rig, BASE, ITEMS, frames, anatomy, sockets)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "gear_loadouts.blend"), copy=True)
log(f"weights of the original body meshes unchanged: {report['deform_weights_unchanged']}; "
    f"saved {OUT / 'gear_loadouts.blend'} in {time.time() - T0:.0f} s")
