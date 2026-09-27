"""The Border Rider in den4ikk669's warrior outfit: the review's renders. Picked frames of Sol's Border Rider states,
rendered the way his atlas renders them (render_private_frames.py's fixed camera and ground pivot, 57.37 px/m,
Blender Workbench, the horse and rider layers together as the game draws them) and in Cycles under the sprite rig's
light, for "now" (his scene as it is) and "new" (in the warrior outfit with the cavalry bow, warrior.py). Sol's
builders make every pose; nothing of his is edited or saved. One headless Blender per mode and variant, from the
repository root:

  pwsh -File art/horse/blender.ps1 art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend art/border_rider_warrior/render_review.py review_ride_new ride new

Modes: ride (the atlas's ride block, which is the gallop, with close-ups of the rider), walk (his mounted builder's
review gait; the atlas has none), shot (the standing shot), death (the fall). Variants: now, new. Images go to
_work/review/<variant>/<engine>/<state>_<phase>[x]_f<facing>.png (engine: workbench, cycles) and close_*.png.
"""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parent
sys.path[:0] = [str(ART / "border_rider"), str(ART / "horse"), str(ART / "hoplite" / "sprites"), str(HERE)]
import br_common as br  # noqa: E402
import build_mounted as bm  # noqa: E402
import render_private_frames as rpf  # noqa: E402
import render_sprites as rs  # noqa: E402

hc = br.hc
OUT = HERE / "_work" / "review"
CFG = json.loads((ART / "hoplite" / "sprites" / "sprite_config.json").read_text(encoding="utf-8"))
SAMPLES = 64
FACINGS = (1, 3, 5, 7)
# picked frames per mode: (state, phase index, the in-between) as his writer names them; the walk is rendered here
PICKS = {"ride": {("ride", 0, False), ("ride", 4, False)}, "walk": {("walk", 0, False), ("walk", 4, False)},
         "shot": {("shot", 19, False), ("shot", 21, False)},
         "death": {("death", 5, False), ("death", 11, False), ("death", 23, False)}}
CLOSE = {"front": (Vector((0.0, 1.0, -0.12)), 1.25), "3q": (Vector((0.8, 1.0, -0.3)), 1.25)}
_SCENE = {}


class ReviewWriter(rpf.FrameWriter):
    """His private atlas writer's camera and pivot; only the picked frames, both layers in one image, in Workbench
    (as the atlas) and, for "new", Cycles too."""

    def __init__(self, root, size, picks, variant):
        super().__init__(root, None, size, resume=False)
        self.picks, self.variant = picks, variant
        self.engines = ("workbench", "cycles") if variant == "new" else ("workbench",)
        self.draped = None

    def frame(self, layer, block, index, facing, alternate=False):
        if layer != "rider" or (block, index, bool(alternate)) not in self.picks or facing not in FACINGS:
            return
        self.ready()
        key = (block, index, bool(alternate))
        if self.variant == "new" and self.draped != key:
            import warrior
            push = warrior.drape(_SCENE["sc"], _SCENE["kit"])
            print(f"## drape {key}: largest push {push:.3f} m; crossings {warrior.crossings()}", flush=True)
            self.draped = key
        self.tt.rotation_euler.z = hc.facing_turn(facing)
        bpy.context.view_layer.update()
        for engine in self.engines:
            use(engine)
            path = self.root / engine / f"{block}_{index + 1:02d}{'x' if alternate else ''}_f{facing}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            hc.gk.render_png(self.cam, path, (self.size, self.size))
        use("workbench")
        self.done += 1
        if block == "ride" and index == 0 and not alternate and facing == FACINGS[-1]:
            closeups(self, self.root)                  # the rider close up at the gallop's first phase


def use(engine):
    if engine == "workbench":
        hc.setup_render(True)                          # his atlas's set-up (render_private_frames.FrameWriter.ready)
    else:
        rs.setup_render(CFG, SAMPLES)
        rs.setup_lights(CFG, CFG["lighting"]["preset"])
        bpy.context.scene.render.film_transparent = True


def wear_on_build():
    """Every builder's kit put on the warrior outfit and the cavalry bow as it is built; the shot's string drawn
    over the cavalry bow's recurves."""
    import warrior
    build_kit = bm.build_kit

    def build(sc, rider, hr, back_z, bow=None, string=True):
        kit = build_kit(sc, rider, hr, back_z, bow, string)
        warrior.wear(sc, kit, string)
        _SCENE.update(sc=sc, kit=kit)
        return kit
    bm.build_kit = build

    def string_mesh(top, nock, bottom):
        sc, kit = _SCENE["sc"], _SCENE["kit"]
        return warrior.string_path_mesh(sc.tt.matrix_world.inverted() @ kit["bow"].matrix_world, nock)
    br.string_mesh = string_mesh


def closeups(writer, root):
    """The rider close up, front and three-quarter, at the pose on screen."""
    cam = hc.gk.ensure_camera("Warrior_Review_Close")
    rig = bpy.data.objects[br.RIG]
    writer.tt.rotation_euler.z = 0.0                   # (the last facing turned it)
    bpy.context.view_layer.update()
    target = rig.matrix_world @ rig.pose.bones["spine_03"].head + Vector((0.0, 0.0, -0.05))
    for name, (d, size) in CLOSE.items():
        hc.gk.aim_camera(cam, target, d, size)
        for engine in writer.engines:
            use(engine)
            path = root / engine / f"close_{name}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            hc.gk.render_png(cam, path, (600, 600))
    use("workbench")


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
        if not any(("walk", p, bool(alt)) == pick for pick in writer.picks):
            continue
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
    assert mode in PICKS and variant in ("now", "new"), args
    if variant == "new":
        wear_on_build()
    root = OUT / variant
    size = rpf.DEATH_SIZE if mode == "death" else rpf.SIZE
    writer = ReviewWriter(root, size, PICKS[mode], variant)
    if mode == "walk":                                  # (one of his scenes per process: a second adds a second horse)
        walk(writer)
    elif mode == "ride":
        rpf.mounted(writer)
    elif mode == "shot":
        rpf.actions(writer)
    else:
        rpf.idle_or_death(writer, "death")
    print(f"## done {mode} {variant}: {writer.done} frames", flush=True)


main()
