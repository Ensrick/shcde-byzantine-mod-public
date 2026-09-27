"""The Border Rider in den4ikk669's warrior outfit: the review's renders. Picked frames of Sol's Border Rider states,
rendered the way his atlas renders them (render_private_frames.py's fixed camera and ground pivot, 57.37 px/m,
Blender Workbench, the horse and rider layers together as the game draws them) and in Cycles under the sprite rig's
light, for "now" (his scene as it is), "new" (in the warrior outfit with the cavalry bow, warrior.py) and "shield" (new
with the Chi-Rho shield, chi_rho_shield.py: at the saddle, and on his left arm in melee). The team colour (the tunic
and the shield's face) shows in red, the game's palette 1, and in blue at BLUE. Sol's builders make every pose;
nothing of his is edited or saved. One headless Blender per mode and variant, from the repository root:

  pwsh -File art/horse/blender.ps1 art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend art/border_rider_warrior/render_review.py review_ride_new ride new

Modes: ride (the atlas's ride block, which is the gallop, with close-ups of the rider), walk (his mounted builder's
review gait; the atlas has none), shot (the standing shot and the melee), death (the fall), and lone (the shield alone,
variant shield). Variants: now, new, shield. Images go to _work/review/<variant>/<engine>/<state>_<phase>[x]_f<facing>
[_blue].png (engine: workbench, cycles) and close_*.png. With the shield every pose is draped and its crossings printed.
A third argument, layer or mask, renders only the gallop's and the shot's picks in his atlas's rider layer
(body_horse_archer_top: every mesh but the horse, BR_Tack, BR_Reins and his legs and feet), in Workbench, as his atlas
renders it (the team colour neutral) or as its team-mask ID pass (team colour white, all else black), into
<variant>/layer and <variant>/mask; test_atlas.py packs them for TeamMaskChecks.
"""

import json
import sys
from contextlib import contextmanager
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ART = HERE.parent
sys.path[:0] = [str(ART / "border_rider"), str(ART / "horse"), str(ART / "hoplite" / "sprites"), str(HERE)]
import br_common as br  # noqa: E402
import build_mounted as bm  # noqa: E402
import chi_rho_shield as cs  # noqa: E402
import render_private_frames as rpf  # noqa: E402
import render_sprites as rs  # noqa: E402

hc = br.hc
OUT = HERE / "_work" / "review"
CFG = json.loads((ART / "hoplite" / "sprites" / "sprite_config.json").read_text(encoding="utf-8"))
SAMPLES = 64
FACINGS = (1, 3, 5, 7)
# picked frames per mode: (state, phase index, the in-between) as his writer names them; the walk is rendered here
PICKS = {"ride": {("ride", 0, False), ("ride", 4, False)}, "walk": {("walk", 0, False), ("walk", 4, False)},
         "shot": {("shot", 19, False), ("shot", 21, False), ("melee", 3, False), ("melee", 7, False)},
         "death": {("death", 5, False), ("death", 11, False), ("death", 23, False)}}
# the rider close up (view, m across), about the middle of his chest and pelvis, from above as the game's camera looks
# (so the view passes over the horse's head): the whole front of the mail and the parting over the saddle in view
CLOSE = {"front": (Vector((0.0, 1.0, -0.5)), 1.45), "back": (Vector((0.0, -1.0, -0.5)), 1.45),
         "3q": (Vector((0.8, 1.0, -0.5)), 1.45), "3q_left": (Vector((-0.8, 1.0, -0.5)), 1.45)}
# the team colour (the tunic, the shield's face): these frames in blue too (the game's palette 2; red, palette 1,
# elsewhere) at these facings (the front; his left, the shield's side)
BLUE, BLUE_FACINGS = {("ride", 0), ("shot", 19), ("melee", 7)}, (3, 5)
# the shield's close-ups where he carries it (view, m across); alone: px and m across, close up and at game scale
SHIELD_CLOSE = {"saddle": (Vector((-1.0, 0.25, -0.3)), 1.5), "arm": (Vector((-0.9, 1.0, -0.3)), 1.4)}
LONE = {"close": (480, 0.66), "game": (38, 38 / hc.GAME_PPM)}
FOREARM_L = ("lowerarm", "hand", "index", "middle", "ring", "pinky", "thumb")    # (bones ending "_l")
_SCENE = {}


class ReviewWriter(rpf.FrameWriter):
    """His private atlas writer's camera and pivot; only the picked frames. The beauty pass: both layers in one image,
    in Workbench (as the atlas) and, for new and shield, Cycles too. The layer and mask passes: his rider layer only,
    in Workbench, the gallop's and the shot's picks."""

    def __init__(self, root, size, picks, variant, kind="beauty"):
        super().__init__(root, None, size, resume=False)
        self.picks, self.variant, self.kind = picks, variant, kind
        if kind != "beauty":
            self.picks = {p for p in picks if p[0] in ("ride", "shot")}
        self.engines = ("workbench",) if variant == "now" or kind != "beauty" else ("workbench", "cycles")
        self.posed = None
        self.team_regions = None

    def ready(self):
        first = self.cam is None
        super().ready()
        if first and self.kind == "mask":
            self.team_regions = mask_scene(self.variant)
            print(f"## team mask ID pass: {self.team_regions}", flush=True)

    def frame(self, layer, block, index, facing, alternate=False):
        if layer != "rider":
            return
        key = (block, index, bool(alternate))
        if key != self.posed:
            self.posed = key
            self.pose_ready(key)
        if key not in self.picks or facing not in FACINGS:
            return
        self.ready()
        self.tt.rotation_euler.z = hc.facing_turn(facing)
        bpy.context.view_layer.update()
        stem = f"{block}_{index + 1:02d}{'x' if alternate else ''}_f{facing}"
        if self.kind != "beauty":
            if self.kind == "mask":
                blacken_late(self.variant)
            with rider_layer():
                self.render(self.kind, stem)
        else:
            blue = (block, index) in BLUE and facing in BLUE_FACINGS and self.variant != "now"
            for engine in self.engines:
                use(engine)
                self.render(engine, stem)
                if blue:
                    tint_all(cs.BLUE)
                    self.render(engine, stem + "_blue")
                    tint_all(cs.RED)
            use("workbench")
        self.tt.rotation_euler.z = 0.0                 # (his builders' checks read the scene unturned)
        bpy.context.view_layer.update()
        self.done += 1
        if self.kind == "beauty" and facing == FACINGS[-1] and not alternate:
            if block == "ride" and index == 0:
                closeups(self, self.root)              # the rider close up at the gallop's first phase
            if block == "melee" and index == 7 and "shields" in _SCENE:
                shield_closeup(self, "arm")            # the shield on his arm at the melee's first strike

    def render(self, engine, stem):
        path = self.root / engine / f"{stem}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        hc.gk.render_png(self.cam, path, (self.size, self.size))

    def pose_ready(self, key):
        """A new pose on screen: the shield where he carries it; the outfit draped for the picks, or, in the beauty
        pass with the shield, for every pose, whose crossings are checked on each."""
        check = "shields" in _SCENE and self.kind == "beauty"
        if self.variant == "now" or not (check or key in self.picks):
            return
        import warrior
        shield = carry_for(key[0]) if "shields" in _SCENE else None
        push = warrior.drape(_SCENE["sc"], _SCENE["kit"])
        line = f"## pose {key}: drape's largest push {push:.3f} m; skirt crossings {warrior.crossings()}"
        if check:
            low = float(hc.ac.world_mesh(shield)[0][:, 2].min()) - hc.GROUND_Z
            line += f"; shield crossings {shield_crossings(shield)}; its lowest point {low:.3f} m above the ground"
        print(line, flush=True)


def use(engine):
    if engine == "workbench":
        hc.setup_render(True)                          # his atlas's set-up (render_private_frames.FrameWriter.ready)
    else:
        rs.setup_render(CFG, SAMPLES)
        rs.setup_lights(CFG, CFG["lighting"]["preset"])
        bpy.context.scene.render.film_transparent = True


@contextmanager
def rider_layer():
    """His writer's rider layer: every mesh but the horse, the tack, the reins and his legs and feet."""
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    original = {o: o.hide_render for o in meshes}
    try:
        for o in meshes:
            if o.name == "Horse" or o.name in rpf.HORSE_KIT | rpf.LOWER:
                o.hide_render = True
        bpy.context.view_layer.update()
        yield
    finally:
        for o, hidden in original.items():
            o.hide_render = hidden
        bpy.context.view_layer.update()


def team_white(variant):
    return {m.name for m in bpy.data.materials if m.get("team_colour")} if variant != "now" else {"BR_TeamMask_Cloth"}


def mask_scene(variant):
    """The team-mask ID pass: now, his own (art/border_rider/team_mask.py: his tunic's skirt and sleeves); new and
    shield, the materials marked team colour (the tunic, the shield's face) white, all else black, flat, as his."""
    if variant == "now":
        import team_mask
        return team_mask.prepare_scene()
    white = team_white(variant)
    black = bpy.data.materials.new("Warrior_TeamMask_Black")
    for m in bpy.data.materials:
        m.diffuse_color = (1.0, 1.0, 1.0, 1.0) if m.name in white else (0.0, 0.0, 0.0, 1.0)
    for obj in bpy.data.objects:
        if obj.type == "MESH" and not obj.data.materials:
            obj.data.materials.append(black)
    shading = bpy.context.scene.display.shading
    shading.color_type = "MATERIAL"
    shading.light = "FLAT"
    shading.show_shadows = False
    shading.show_cavity = False
    shading.show_object_outline = False
    return {"white_materials": sorted(white)}


def blacken_late(variant):
    """New props' materials (a string, an arrow) black, as his team_mask.blacken_late_materials."""
    white = team_white(variant)
    for m in bpy.data.materials:
        if m.name not in white:
            m.diffuse_color = (0.0, 0.0, 0.0, 1.0)


def wear_on_build(shield=False, team=cs.RED):
    """Every builder's kit put on the warrior outfit and the cavalry bow as it is built, the team colour in `team`
    (None: neutral), and with `shield` the Chi-Rho shield at the saddle, and one for his arm, seated at the melee's
    first pose, the melee's rein arm held for it; the shot's string drawn over the cavalry bow's recurves."""
    import warrior
    build_kit = bm.build_kit
    if shield:
        cs.hold_for_melee()

    def build(sc, rider, hr, back_z, bow=None, string=True):
        kit = build_kit(sc, rider, hr, back_z, bow, string)
        warrior.wear(sc, kit, string)
        _SCENE.update(sc=sc, kit=kit)
        if shield:
            arm = cs.build("BR_Chi_Rho_Shield_Arm")
            arm.hide_render = True
            _SCENE["shields"] = {"saddle": cs.carry(cs.build("BR_Chi_Rho_Shield_Saddle"), sc, "saddle"), "arm": arm}
        tint_all(team)
        return kit
    bm.build_kit = build

    def string_mesh(top, nock, bottom):
        sc, kit = _SCENE["sc"], _SCENE["kit"]
        return warrior.string_path_mesh(sc.tt.matrix_world.inverted() @ kit["bow"].matrix_world, nock)
    br.string_mesh = string_mesh


def tint_all(team):
    """The team colour, the tunic and the shields' faces, in a team's colour (None: neutral)."""
    import warrior
    warrior.tint(team)
    for obj in _SCENE.get("shields", {}).values():
        cs.tint(obj, team)


def carry_for(block):
    """The shield he carries in this block, the other hidden: on his left arm in melee (seated at its first pose, the
    fist on the reins), else at the saddle (in the death the horse falls on its left side, onto it)."""
    shields = _SCENE["shields"]
    on_arm = block == "melee"
    if on_arm and shields["arm"].parent is None:
        cs.carry(shields["arm"], _SCENE["sc"], "arm")
    shields["arm"].hide_render, shields["saddle"].hide_render = not on_arm, on_arm
    return shields["arm"] if on_arm else shields["saddle"]


def shield_crossings(shield):
    """Triangle pairs where the shield crosses what is shown of the horse, the tack and reins, his outfit and hands
    (his left forearm and hand apart: they pass through the arm shield's straps), the quiver, the bow case, the bow,
    and the spear and its strap."""
    import warrior
    sc, kit = _SCENE["sc"], _SCENE["kit"]
    co, tr = hc.ac.world_mesh(shield)
    mine = BVHTree.FromPolygons(co.tolist(), tr.tolist(), all_triangles=True)

    def hits(objs):
        objs = [o for o in objs if o is not None and not o.hide_render]
        return len(mine.overlap(bm.tree_of(objs))) if objs else 0
    out = {"horse": hits([sc.horse_mesh]), "tack": hits([kit["tack"], kit["reins"]]), "quiver": hits([kit["quiver"]]),
           "case": hits([kit["case"]]), "bow": hits([kit["bow"]]), "spear": hits([kit["spear"], kit["strap"]])}
    dco, dtr = hc.ac.world_mesh(warrior._STATE["display"])
    inside = forearm_mask()[dtr].any(axis=1)
    for name, t in (("rider", dtr[~inside]), ("forearm_l", dtr[inside])):
        out[name] = len(mine.overlap(BVHTree.FromPolygons(dco.tolist(), t.tolist(), all_triangles=True))) if len(t) else 0
    out["rider"] += hits([bpy.data.objects.get("Male_Peasant_Arms")])
    return out


def forearm_mask():
    """The outfit's vertices that ride his left forearm and hand (weight at least 0.5)."""
    if "forearm" not in _SCENE:
        import warrior
        src = warrior._STATE["source"]
        names = {g.index: g.name for g in src.vertex_groups}
        w = np.zeros(len(src.data.vertices))
        for v in src.data.vertices:
            w[v.index] = sum(g.weight for g in v.groups
                             if names.get(g.group, "").endswith("_l") and names[g.group].startswith(FOREARM_L))
        _SCENE["forearm"] = w >= 0.5
    return _SCENE["forearm"]


def closeups(writer, root):
    """The rider close up from the front, the back and three-quarters either side, at the pose on screen (and the
    shield at the saddle)."""
    cam = hc.gk.ensure_camera("Warrior_Review_Close")
    rig = bpy.data.objects[br.RIG]
    writer.tt.rotation_euler.z = 0.0                   # (the last facing turned it)
    bpy.context.view_layer.update()
    pb = rig.pose.bones
    target = rig.matrix_world @ (0.5 * (pb["spine_03"].head + pb["pelvis"].head))
    for name, (d, size) in CLOSE.items():
        hc.gk.aim_camera(cam, target, d, size)
        for engine in writer.engines:
            use(engine)
            path = root / engine / f"close_{name}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            hc.gk.render_png(cam, path, (600, 600))
    use("workbench")
    if "shields" in _SCENE:
        shield_closeup(writer, "saddle")


def shield_closeup(writer, where):
    """The shield where he carries it, close up from his left at the pose on screen: at the saddle with his leg and the
    bow case, or on his arm with the rider."""
    cam = hc.gk.ensure_camera("Warrior_Review_Close")
    writer.tt.rotation_euler.z = 0.0
    bpy.context.view_layer.update()
    target = _SCENE["shields"][where].matrix_world.translation.copy()
    if where == "arm":
        rig = bpy.data.objects[br.RIG]
        target = target.lerp(rig.matrix_world @ rig.pose.bones["spine_03"].head, 0.5)
    else:
        target += Vector((0.0, -0.3, 0.2))            # (forward and up: his leg and the case in view)
    d, size = SHIELD_CLOSE[where]
    hc.gk.aim_camera(cam, target, d, size)
    for engine in writer.engines:
        use(engine)
        path = writer.root / engine / f"close_shield_{where}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        hc.gk.render_png(cam, path, (600, 600))
    use("workbench")


def lone():
    """The shield alone, upright and facing the camera as a unit facing it would carry it, seen from the game's camera
    (the sprite rig's lights are set for it): close up and at game scale, red and blue, in both engines."""
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            obj.hide_render = True
    shield = cs.build()
    at = Vector((0.0, 0.0, 1.0))
    shield.matrix_world = cs.frame(at, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
    cam = hc.gk.ensure_camera("Warrior_Review_Shield")
    for team, tag in ((cs.RED, "red"), (cs.BLUE, "blue")):
        cs.tint(shield, team)
        for name, (px, size) in LONE.items():
            hc.gk.aim_camera(cam, at, hc.GAME_DIR, size)
            for engine in ("workbench", "cycles"):
                use(engine)
                path = OUT / "shield" / engine / f"shield_{name}_{tag}.png"
                path.parent.mkdir(parents=True, exist_ok=True)
                hc.gk.render_png(cam, path, (px, px))


def walk(writer):
    """His mounted walk (build_mounted.py's review gait; the atlas has none), posed as render_private_frames.mounted
    poses the gallop."""
    sc, rider, hr, torso_rest, back_z, s0, _calib = bm.setup()
    saved = json.loads((br.DATA / "mounted.json").read_text(encoding="utf-8"))
    bm.load_calibration(rider, saved["calibration"])
    kit = bm.build_kit(sc, rider, hr, back_z)
    _SCENE.update(sc=sc, kit=kit)
    horse_poses = [sc.horse_pose("Horse_Walk", k) for k in range(br.N)]
    saddles = [br.saddle_frame(hp, s0, torso_rest) for hp in horse_poses]
    absorb = br.absorb_pitch(saddles)
    samples = [dict(zip(("pose", "rep", "bow"), rider.solve(S, hp, th)), hp=hp) for hp, S, th in zip(horse_poses, saddles, absorb)]
    lines = [br.spear_rest_line(s["pose"], kit["anchors"]) for s in samples]
    spears, _sway = br.simulate_spear([p for p, _d in lines], [d for _p, d in lines],
                                      [s["pose"].m["spine_03"].to_3x3().col[0].copy() for s in samples])
    for k, s in enumerate(samples):
        p, alt = divmod(k, 2)
        if "shields" not in _SCENE and ("walk", p, bool(alt)) not in writer.picks:
            continue                                    # (with the shield every pose is checked)
        hc.play(sc.horse, bpy.data.actions["Horse_Walk"])
        hc.frame_set(k)
        bm.apply_rider(sc, s["pose"])
        kit["spear"].matrix_basis = spears[k]
        bm.set_strap(kit["strap"], br.strap_path(s["pose"], kit["anchors"], spears[k]))
        bm.set_reins(kit["reins"], br.rein_path(s["hp"]["Head"] @ kit["bit"][1], s["hp"]["Head"] @ kit["bit"][-1],
                                                s["bow"].translation, s["bow"]))
        bpy.context.view_layer.update()
        for facing in FACINGS:
            writer.frame("rider", "walk", p, facing, bool(alt))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    mode, variant = args[0], args[1]
    kind = args[2] if len(args) > 2 else "beauty"
    assert (mode in PICKS and variant in ("now", "new", "shield")) or (mode, variant) == ("lone", "shield"), args
    assert kind in ("beauty", "layer", "mask") and (kind == "beauty" or mode in ("ride", "shot")), args
    if mode == "lone":
        lone()
        print("## done lone shield", flush=True)
        return
    if variant != "now":
        wear_on_build(shield=variant == "shield", team=cs.RED if kind == "beauty" else None)
    root = OUT / variant
    size = rpf.DEATH_SIZE if mode == "death" else rpf.SIZE
    writer = ReviewWriter(root, size, PICKS[mode], variant, kind)
    if mode == "walk":                                  # (one of his scenes per process: a second adds a second horse)
        walk(writer)
    elif mode == "ride":
        rpf.mounted(writer)
    elif mode == "shot":
        rpf.actions(writer)
    else:
        rpf.idle_or_death(writer, "death")
    print(f"## done {mode} {variant} {kind}: {writer.done} frames; team regions {writer.team_regions}", flush=True)


if __name__ == "__main__":
    main()
