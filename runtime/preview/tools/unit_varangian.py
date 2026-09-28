"""The Varangian on the Swordsman carrier, one complete private atlas per loadout, for render_unit_sprites.py.

Three permanent loadouts (DESIGN.md): danish_axe (two-handed Danish axe, round shield on the back),
sword_shield (sword and round shield), one_hand_axe (one-handed axe and round shield). Each loadout fills every
Swordsman slot (1,056 frames and the walk's 128 in-betweens), so an identity route can give each Varangian
its own loadout's atlas. Blocks are named <loadout>_<state>.

Sources, all read only (the .blend is opened and never saved):
  walk, idle, celebrate, deaths  Sol's core states: art/varangian/data/{walk,idle,celebrate,deaths}.json
                                 (e7e2dc0, 6d32283, d31b680, 4147946) on Varangian_Core.blend's rig and kit
  melee                          hoplite-actions' B3 attacks: art/varangian/b3/data/<loadout>.json (9ad1050,
                                 e36c8cd, 14a0e7b); the first action fills variant 0, the second variant 1
  gear                           the downloaded weapon and shield models, put on every loadout's kit in memory by
                                 art/varangian/gear/gear_models.py (wear_core_kit) from the git-ignored prepared
                                 files in art/varangian/gear/_source/prepared/, which each block's frames.json
                                 lists; VARANGIAN_GEAR=procedural keeps the .blend's own props. The states and
                                 attacks were re-made with this gear in a903526 and cee0748. The helmet and the
                                 mail render as polished steel and Sol's lamellar toned down
                                 (gear_models.steel_look), in memory as well.
  armour                         nordwar's lamellar armour without its helmet and mayconcorreia67's helmet, worn
                                 over his body in memory by art/varangian/gear/armour.py (wear_armour) from the same
                                 prepared folder, in place of the outfit's coat, plates, helmet and mail (ARMOUR: the
                                 helmet with its mail aventail over his lower face, A, or without it, B:
                                 VARANGIAN_AVENTAIL=1 or 0, A when unset)
Every frame is posed from the JSON rows (body bones, root and pelvis locations, digits) and the props'
armature-space matrices, the way Sol's builders pose them (varangian_core_common.py: place_props; the deaths'
blood from phase 20 at its armature-space place, the arrow in death B). The keyed actions in the .blend are
cleared in memory so they cannot override those poses. The attacks' fingers are the loadout's walk digits
(the base hand pose with the B3 grip, as make_kit sets them) with the attack's own digits over them.

Slots (art/hoplite/CARRIER_SWORDSMAN.md):
  walk       8 x phase + facing, phases 0-15, with the in-betweens (x): 0-127
  melee0     variant 0 (the overhead blow): 8 x phase + 216 + facing, phases 1-12: 224-319 (also attack a building)
  melee1     variant 1 (the lunge): 8 x phase + 312 + facing: 320-415
  idle       phase + 127 + 24 x pair, phases 1-24, four facing pairs: 128-223
  celebrate  448 + 4 x (phase - 1) + pair, phases 1-16, phase-major as Sol built it: 448-511
  deathA     states 112, 114-116: 8 x phase + 504 + facing, phases 1-24: 512-703
  deathC     state 113 (forward): 8 x phase + 696 + facing: 704-895
  deathB     state 111 (the arrow): 8 x phase + 888 + facing: 896-1087
A facing pair h holds facings 2h and 2h + 1; its frames are rendered halfway between them (facing 2h + 0.5), so
neither facing is more than 22.5 deg off.

Button pictures (system Python, after the atlases are built):
  py -3.13 runtime/preview/tools/unit_varangian.py buttons [atlas root]
writes <root>/Varangian/<loadout>/button.png from each loadout's walk phase 0, facing 2 (slot 2).
"""
import json
import math
import os
import sys
from pathlib import Path

try:
    import bpy
    from mathutils import Matrix, Quaternion, Vector
except ImportError:          # unit_info.py and the button pictures run in system Python
    bpy = None

REPO = Path(__file__).resolve().parents[3]
FOLDER = REPO / "art" / "varangian"
BLEND = FOLDER / "Varangian_Core.blend"
UNIT = "Varangian"
FILE = "body_swordsman"
MAX_SLOT = 1087              # the file's highest slot (PreviewCatalog, spriteLoader.addGMFile)
# INPUTS[0] is the .blend; the others are the data every frame is posed from, and the gear and armour loaders
INPUTS = ("art/varangian/Varangian_Core.blend", "art/varangian/data/walk.json", "art/varangian/data/idle.json",
          "art/varangian/data/celebrate.json", "art/varangian/data/deaths.json",
          "art/varangian/b3/data/danish_axe.json", "art/varangian/b3/data/sword_shield.json",
          "art/varangian/b3/data/one_hand_axe.json", "art/varangian/gear/gear_models.py",
          "art/varangian/gear/armour.py")
# the armour he wears (armour.wear_armour): the prepared helmet's key, and its mail aventail on (A, the author's pick:
# the helmet as modelled, the mail over his lower face) or off (B: his face and neck bare under the helmet), by the
# environment's VARANGIAN_AVENTAIL=1 or 0 (A when unset; the identity renderer records it in each block's frames.json)
ARMOUR = {"helmet": "varangian_helmet", "aventail": os.environ.get("VARANGIAN_AVENTAIL", "1") != "0"}
# loadout: (action suffix, weapon prop key, (variant 0 attack, variant 1 attack))
LOADOUTS = {
    "danish_axe": ("DanishAxe", "axe", ("Varangian_B3_Danish_Axe_Chop", "Varangian_B3_Danish_Axe_Cut")),
    "sword_shield": ("SwordShield", "sword", ("Varangian_B3_Sword_Cut", "Varangian_B3_Sword_Lunge")),
    "one_hand_axe": ("OneHandAxe", "axe", ("Varangian_B3_Hand_Axe_Chop", "Varangian_B3_Hand_Axe_Cut")),
}
STATES = ("walk", "melee0", "melee1", "idle", "celebrate", "deathA", "deathC", "deathB")
BLOCKS = [f"{loadout}_{state}" for loadout in LOADOUTS for state in STATES]
# left out of the ground shadow: the flat blood pools, and the weapons, whose shadow would lie on the ground as a
# long line in front of him (the Hoplite pipeline leaves out its spear for the same reason); and the helmet's bands,
# guard and mail rings (430,000 of its 471,000 faces), which lie on its bowl and coif, whose shadow covers theirs
SHADOW_EXCLUDE = (tuple(f"Varangian_Core_Death_{loadout}_Blood" for loadout in LOADOUTS)
                  + tuple(f"Varangian_Core_{loadout}_Weapon" for loadout in LOADOUTS)
                  + ("Varangian_Helmet_Silver", "Varangian_Helmet_Gold", "Varangian_Helmet_Mail"))
FACINGS = range(8)
DEATH_BASE = {"deathA": 504, "deathC": 696, "deathB": 888}
BLOOD_FROM_PHASE = 20        # varangian_deaths.py: the pool shows from the 20th phase
BUTTON_SLOT = 2              # walk phase 0, facing 2: each loadout's weapon shows, so the three buttons differ


def split(block):
    for loadout in LOADOUTS:
        if block.startswith(loadout + "_") and block[len(loadout) + 1:] in STATES:
            return loadout, block[len(loadout) + 1:]
    raise SystemExit(f"{block}: not a Varangian block ({', '.join(BLOCKS)})")


def frames(block):
    """(phase, facing, in-between, slot) for every frame of a block."""
    _loadout, state = split(block)
    if state == "walk":
        return [(p, f, alt, 8 * p + f) for p in range(16) for alt in (False, True) for f in FACINGS]
    if state == "melee0":
        return [(p, f, False, 8 * p + 216 + f) for p in range(1, 13) for f in FACINGS]
    if state == "melee1":
        return [(p, f, False, 8 * p + 312 + f) for p in range(1, 13) for f in FACINGS]
    if state == "idle":
        return [(p, 2 * h + 0.5, False, p + 127 + 24 * h) for p in range(1, 25) for h in range(4)]
    if state == "celebrate":
        return [(p, 2 * h + 0.5, False, 448 + 4 * (p - 1) + h) for p in range(1, 17) for h in range(4)]
    return [(p, f, False, 8 * p + DEATH_BASE[state] + f) for p in range(1, 25) for f in FACINGS]


def matrix(rows):
    flat = [v for row in rows for v in row] if isinstance(rows[0], list) else list(rows)
    return Matrix([flat[0:4], flat[4:8], flat[8:12], flat[12:16]])


class Posing:
    """Poses one frame from the JSON data on Varangian_Core.blend; the .blend is never saved. wear=False leaves
    the armour off (the reviews that show him before and after it)."""

    def __init__(self, wear=True):
        # the downloaded gear: every loadout's weapon and shield get the prepared models' meshes (none with
        # VARANGIAN_GEAR=procedural); only in memory, as the .blend is never saved
        if str(FOLDER / "gear") not in sys.path:
            sys.path.insert(0, str(FOLDER / "gear"))
        import gear_models
        self.worn = gear_models.wear_core_kit()
        print(f"## gear worn: {self.worn or 'none, the procedural props'}", flush=True)
        # the helmet and mail as polished steel (the author, 2026-09-27: every troop's helmet looks metallic)
        self.steel = gear_models.steel_look()
        print(f"## steel {gear_models.STEEL} on (their own values): {self.steel}", flush=True)
        # the armour and helmet over his body, in place of the outfit's coat, plates, helmet and mail
        self.armour = []
        if wear:
            import armour
            self.armour = [o.name for o in armour.wear_armour(ARMOUR["helmet"], ARMOUR["aventail"])]
            print(f"## armour worn {ARMOUR}: {self.armour}; his body shown {armour._WORN['shown']}", flush=True)
        obj = bpy.data.objects
        self.rig = obj["Shared_Humanoid_CC0_Rig"]
        self.turntable = obj["Shared_Humanoid_Height"]
        self.kit = {loadout: {"weapon": obj[f"Varangian_Core_{loadout}_Weapon"],
                              "shield": obj[f"Varangian_Core_{loadout}_Shield"],
                              "arrow": obj[f"Varangian_Core_Death_{loadout}_Arrow"],
                              "blood": obj[f"Varangian_Core_Death_{loadout}_Blood"]} for loadout in LOADOUTS}
        for o in [self.rig] + [x for k in self.kit.values() for x in k.values()]:
            if o.animation_data:
                o.animation_data.action = None
                for track in o.animation_data.nla_tracks:
                    track.mute = True
            # the file keeps the loadouts it is not showing disabled in viewports, which leaves them out of the
            # depsgraph the shadow and bounds are measured from (their matrices would go stale)
            o.hide_viewport = False
        for pb in self.rig.pose.bones:
            if pb.rotation_mode != "QUATERNION":
                q = pb.matrix_basis.to_quaternion()
                pb.rotation_mode = "QUATERNION"
                pb.rotation_quaternion = q
        read = lambda rel: json.loads((REPO / rel).read_text(encoding="utf-8"))  # noqa: E731
        self.data = {name: read(f"art/varangian/data/{name}.json") for name in ("walk", "idle", "celebrate", "deaths")}
        self.b3 = {loadout: read(f"art/varangian/b3/data/{loadout}.json") for loadout in LOADOUTS}
        self.covered = {}
        self.restore()

    def action(self, block, phase, alt):
        """(action name, its data, row index, digits by bone for this frame)."""
        loadout, state = split(block)
        camel, _weapon, attacks = LOADOUTS[loadout]
        walk = self.data["walk"]["actions"][f"Varangian_Core_Walk_{camel}"]
        if state == "walk":           # rows 0-31: phase p at phase_indices[p], its in-between at x_indices[p]
            return (f"Varangian_Core_Walk_{camel}", walk, walk["x_indices" if alt else "phase_indices"][phase],
                    walk["digit_pose_wxyz"])
        if state in ("idle", "celebrate"):
            name = f"Varangian_Core_{state.title()}_{camel}"
            a = self.data[state]["actions"][name]
            return name, a, a["frames"].index(phase), a["digit_pose_wxyz"]
        if state.startswith("melee"):
            name = attacks[int(state[-1])]
            a = self.b3[loadout]["actions"][name]
            digits = dict(walk["digit_pose_wxyz"])
            digits.update(self.b3[loadout]["digit_pose_wxyz"])
            return name, a, a["frames"].index(phase), digits
        name = f"Varangian_Core_Death_{state[-1]}_{camel}"
        a = self.data["deaths"]["actions"][name]
        i = a["frames"].index(phase)
        return name, a, i, {bone: q[i] for bone, q in a["finger_quaternion_by_phase"].items()}

    def describe(self, block, phase, alt):
        return self.action(block, phase, alt)[0]

    def restore(self):
        for k in self.kit.values():
            for o in k.values():
                o.hide_render = True

    def face(self, block, facing):
        self.turntable.rotation_euler.z = math.radians((3 - facing) * 45)

    def pose(self, block, phase, alt):
        loadout, state = split(block)
        _camel, weapon, _attacks = LOADOUTS[loadout]
        name, a, i, digits = self.action(block, phase, alt)
        bones = self.rig.pose.bones
        for bone, rows in a["rotation_quaternion"].items():
            bones[bone].rotation_quaternion = Quaternion(rows[i])
        for bone, rows in a["location"].items():
            bones[bone].location = Vector(rows[i])
        for bone, q in digits.items():
            bones[bone].rotation_quaternion = Quaternion(q)
        kind = state if not state.startswith("melee") else "melee"
        if kind not in self.covered:          # once per kind: every rig bone must be set by the data
            left = sorted(set(b.name for b in bones) - set(a["rotation_quaternion"]) - set(digits))
            self.covered[kind] = left
            print(f"## {kind}: rig bones not set by the data: {left or 'none'}", flush=True)
        for key, k in self.kit.items():
            mine = key == loadout
            k["weapon"].hide_render = k["shield"].hide_render = not mine
            k["arrow"].hide_render = not (mine and state == "deathB")
            k["blood"].hide_render = not (mine and state.startswith("death") and phase >= BLOOD_FROM_PHASE)
        bpy.context.view_layer.update()
        kit, mw = self.kit[loadout], self.rig.matrix_world
        kit["weapon"].matrix_world = mw @ matrix(a["props_armature_space"][weapon][i])
        kit["shield"].matrix_world = mw @ matrix(a["props_armature_space"]["shield"][i])
        if state.startswith("death"):
            kit["blood"].matrix_world = mw @ matrix(a["blood_armature_space"])
        bpy.context.view_layer.update()


def buttons(root):
    """Each loadout's Map Editor picture: a 96 x 76 window over the upper body of BUTTON_SLOT's frame."""
    import csv
    from PIL import Image
    for loadout in LOADOUTS:
        folder = root / UNIT / loadout / FILE
        rows = {(int(r["slot"]), int(r["alt"])): r for r in
                csv.DictReader(open(folder / "frames.tsv", encoding="utf-8"), delimiter="\t")}
        r = rows[(BUTTON_SLOT, 0)]
        page = Image.open(folder / f"page{r['page']}.png").convert("RGBA")
        x, y, w, h = int(r["x"]), int(r["y"]), int(r["w"]), int(r["h"])
        top = page.height - (y + h)
        frame = page.crop((x, top, x + w, top + h))
        px, py = float(r["pivot_x"]) * w, h - float(r["pivot_y"]) * h            # the feet, from the top-left
        left, top = round(px - 48), round(py - 106)
        canvas = Image.new("RGBA", (96, 76), (0, 0, 0, 0))
        canvas.alpha_composite(frame, dest=(max(-left, 0), max(-top, 0)), source=(max(left, 0), max(top, 0)))
        out = root / UNIT / loadout / "button.png"
        if out.exists():
            n = 1
            while out.with_name(f"button.bak.v{n}.png").exists():
                n += 1
            out.rename(out.with_name(f"button.bak.v{n}.png"))
        canvas.save(out)
        print(f"{loadout}: {out} from slot {BUTTON_SLOT}")


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "buttons":
    buttons(Path(sys.argv[2]) if len(sys.argv) > 2 else REPO / "runtime" / "preview" / "out" / "identity_units")
