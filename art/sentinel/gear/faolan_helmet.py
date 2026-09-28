"""Look 2 (SENTINEL_LOOK=2, for the author's review; the in-game atlas keeps look 1 until the author's OK): the Sentinel's
helmet, "Helmet test" by Faolan (Sketchfab, CC BY 4.0), with a leather skirt.

The author (2026-09-27): "I found a helmet, all it needs is a leather like skirt around the side, and it'll work
perfectly". At render time only (Sol's files are not touched):
- his helmet (the outfit's Byzantine_Fitted_Helmet, its bowl and mail) is hidden;
- the model (prepare_helmet.py) is fitted on his head bone at FIT (data/helmet_fit.json, fit_helmet.py): the rim
  drawn to his head's own outline all round, a little off it, so no part of his head comes through and no gap shows;
  the nasal bar bent down onto his nose;
- its steel is the model's own maps at the metal standard (STEEL);
- a plain brown leather skirt hangs from the brow band round his sides and back to his neck and the tops of his
  shoulders, his face open (skirt(); SENTINEL_SKIRT "lappets", the default and our pick, or "curtain").
Frames: the head frame (HF) is the Head bone's frame turned so x is his left, y back and z up (the bone's own +Z
points out of his face and +Y up his neck); the helmet frame is the model's (prepare_helmet.py: the inner rim's centre
at the origin, the rim at z = 0, -Y forward) scaled per FIT and placed in HF.

  import faolan_helmet; faolan_helmet.install()      # (sentinel_gear.dress does this when SENTINEL_LOOK=2)
  faolan_helmet.uninstall()                           # (sentinel_gear.undress)
"""

import json
import math
import os
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sentinel_gear as sg  # noqa: E402

KEY = "faolan_helmet"
MODEL = HERE / "_source" / "prepared" / "faolan_helmet.blend"
MESH = "Faolan_Helmet_Model"
FIT_FILE = HERE / "data" / "helmet_fit.json"
NAME = "Look2_Helmet"                 # (not "Sentinel_...": the renders show or hide those per state; he wears this
SKIRT_NAME = "Look2_Helmet_Skirt"     # in every state)
RIG, BONE = "Shared_Humanoid_CC0_Rig", "Head"
HELMET = sg.HELMET                    # his helmet now (the outfit's bowl and mail), hidden in look 2
# the head frame in the Head bone's: x = the bone's x (his left), y = -the bone's z (back), z = the bone's y (up)
HF = Matrix(((1.0, 0.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, -1.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
SKIRT_KIND = os.environ.get("SENTINEL_SKIRT", "lappets")      # "lappets" (our pick) or "curtain"
_STATE = {}


# --------------------------------------------------------------------------- the model and its fit

def fit():
    return json.loads(FIT_FILE.read_text(encoding="utf-8"))


def model():
    """The prepared mesh (model units, helmet frame unscaled), appended once per process."""
    if "model" not in _STATE:
        if not MODEL.exists():
            raise FileNotFoundError(f"{MODEL} is missing: extract helmet-test.zip into art/sentinel/gear/_source/helmet/ "
                                    f"and run art/sentinel/gear/prepare_helmet.py (gear/NOTES.md)")
        with bpy.data.libraries.load(str(MODEL), link=False) as (src, dst):
            dst.meshes = [MESH]
        me = dst.meshes[0]
        me.use_fake_user = False
        for m in me.materials:
            m.use_fake_user = False
        _STATE["model"] = me
    return _STATE["model"]


def angle(x, y):
    """The angle about the helmet's axis, degrees in [0, 360): 0 forward (-Y), 90 his left (+X)."""
    return np.degrees(np.arctan2(x, -y)) % 360.0


def k_at(phi, table):
    """The rim's radial scale (m per model unit) at angles `phi` (degrees), from FIT's table (evenly spaced from 0),
    interpolated round the circle."""
    k = np.asarray(table, float)
    step = 360.0 / len(k)
    t = np.asarray(phi, float) / step
    i = np.floor(t).astype(int) % len(k)
    f = t - np.floor(t)
    return k[i] * (1.0 - f) + k[(i + 1) % len(k)] * f


def nasal_mask(P):
    """The nasal bar's part below the rim (model units, helmet frame)."""
    return (P[:, 2] < -0.005) & (P[:, 1] < -0.3) & (np.abs(P[:, 0]) < 0.2)


def deform(P, f):
    """Model points (n, 3; helmet frame, model units) to the fitted helmet frame (m): across, each point's distance
    from the axis times the rim's scale at its angle (f["k"]); up, times f["sz"]; the nasal below the rim then turned
    about its top edge (f["nasal"]) onto his nose."""
    P = np.asarray(P, float)
    k = k_at(angle(P[:, 0], P[:, 1]), f["k"])
    out = np.empty_like(P)
    out[:, 0] = P[:, 0] * k
    out[:, 1] = P[:, 1] * k
    out[:, 2] = P[:, 2] * f["sz"]
    n = f.get("nasal")
    if n:
        m = nasal_mask(P)
        a = math.radians(n["bend_deg"])
        piv = np.array(n["pivot_m"])
        d = out[m][:, 1:] - piv
        c, s = math.cos(a), math.sin(a)
        # +bend turns the tip back toward his face (+Y) about the x axis through the pivot
        out[m, 1] = piv[0] + c * d[:, 0] - s * d[:, 1]
        out[m, 2] = piv[1] + s * d[:, 0] + c * d[:, 1]
    return out


def placement(f):
    """The fitted helmet frame in HF: its rim's centre at f["centre_hf_m"], its front raised by f["pitch_deg"]."""
    return Matrix.Translation(Vector(f["centre_hf_m"])) @ Matrix.Rotation(math.radians(-f["pitch_deg"]), 4, "X")


def fitted_mesh(f=None):
    """A copy of the model deformed and placed (HF, m), tagged as the model's."""
    f = f or fit()
    src = model()
    me = src.copy()
    P = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", P)
    Q = deform(P.reshape(-1, 3), f)
    M = np.array(placement(f))
    Q = Q @ M[:3, :3].T + M[:3, 3]
    me.vertices.foreach_set("co", Q.reshape(-1))
    me.update()
    me.name = MESH                       # (base.001: the identity renderer knows the model by its key)
    me["gear_model"] = KEY
    return me


def head_frame(rig):
    """HF in world space for the rig's current pose."""
    return rig.matrix_world @ rig.pose.bones[BONE].matrix @ HF


def place(obj, rig):
    """obj (its mesh in HF) on the head bone: bone-parented, its basis set so its world matrix is head_frame()."""
    obj.parent, obj.parent_type, obj.parent_bone = rig, "BONE", BONE
    obj.matrix_parent_inverse = Matrix()
    obj.matrix_basis = Matrix()
    bpy.context.view_layer.update()
    obj.matrix_basis = obj.matrix_world.inverted() @ head_frame(rig)
    bpy.context.view_layer.update()


# --------------------------------------------------------------------------- the steel (the metal standard)

# The model's own maps (prepare_helmet.py): metallic about 0.97 all over, roughness 0.23 on average (a polish), the
# albedo a light grey (0.53 sRGB). At the metal standard (gear/NOTES.md, "The metal"): the metallic map times
# "metal"; the roughness map's 0-1 laid over "rough" (its own variation kept, its mean raised); the colour times
# "tone" (Cycles). Measured with metal_check.py (the pixels at 250 or more on the helmet's own mask).
STEEL = {"metal": 0.93, "rough": (0.45, 0.90), "tone": 1.0}


def _colour(sockets, name):
    return next(s for s in sockets if s.name == name and s.type == "RGBA")


def steel(mat):
    """STEEL on the helmet's material's nodes (Cycles) and its viewport values (Workbench), which metal_look keeps
    (its "viewport_metal")."""
    nodes = mat.node_tree.nodes
    nodes["metal"].inputs[1].default_value = STEEL["metal"]
    rough = nodes["rough"]
    rough.inputs["To Min"].default_value, rough.inputs["To Max"].default_value = STEEL["rough"]
    t = STEEL["tone"]
    _colour(nodes["tone"].inputs, "B").default_value = (t, t, t, 1.0)
    side = json.loads(MODEL.with_suffix(".json").read_text(encoding="utf-8"))
    means = side["map_means_srgb"]
    lo, hi = STEEL["rough"]
    shown = (round(means["metallic"]["mean"][0] * STEEL["metal"], 3),
             round(lo + (hi - lo) * means["roughness"]["mean"][0], 3))
    base = side["viewport"]["colour_linear"]
    mat.diffuse_color = (base[0] * t, base[1] * t, base[2] * t, 1.0)
    mat.metallic, mat.roughness = shown
    mat["viewport_metal"] = shown
    return shown


# --------------------------------------------------------------------------- the leather skirt

# Built in DESIGN (the walk's first frame: his head straight over his chest, his arms down; the idle, rest and
# celebrate turn his head 60 deg against his chest, the shot 78, the melee up to 35 the other way), on the body there,
# then bound to the rig's rest by undoing its skin. Each column of the leather, at an angle about the helmet's axis
# from FRONT_DEG on his left round his back to FRONT_DEG on his right, hangs from the band's outside (its top edge TOP
# up over the band's lower edge), leaning out FLARE_DEG where nothing is under it and pushed out to lie CLEAR off
# whatever is (his ears, jaw, neck, collar, shoulders, the quiver strap, the shield's top), to its LENGTH; the
# columns are then smoothed into each other. Near the band, where the leather is as rigid on his head as the helmet,
# it keeps only CLEAR_TOP. Skinned (_weights): at the band the Head bone's; further down more and more the weights of
# the skin under it, so it follows his head at the top and lies on his shoulders at the foot. CLEAR is what keeps his
# neck out of it as his head turns: at 6 mm the idle crossed (up to 9 pairs), at 8 mm none; the shot turns it 78 deg,
# and at 9 and 12 mm his neck still came through there (up to 117 and 40 pairs), at 16 none. FRONT_DEG 75 (62 first)
# leaves his jaw open for the draw hand (look2_shot.py).
SKIRT = {"front_deg": 75.0, "top": 0.005, "off_band": 0.0015, "thick": 0.003, "clear": 0.016, "clear_top": 0.002,
         "flare_deg": 6.0, "length_m": (0.165, 0.185, 0.200),     # at the front edges, the sides and the back
         "step": 0.005, "cols": 72, "smooth_cols": 2.0,
         "colour": (0.42, 0.28, 0.17), "roughness": 0.7}         # sRGB: a plain brown by his coat's (0.44, 0.29, 0.18)
# the lappets: the same leather cut into strips, side by side at the band, opening to GAP at the foot, their ends round
LAPPETS = {"count": 9, "gap_m": 0.012, "cols": 7}
DESIGN = ("Sentinel_Walk", 1)
# deg his head is turned to his left over his chest there, over the walk's own: built at 20 or 30 the shot's drawing
# and the celebrate crossed less but the melee touched the quiver strap (up to 12 pairs), so 0
DESIGN_TURN = 0.0
DRAPE_ON = ("CC0_Head_Only", "Male_Peasant_Body", "Male_Peasant_Arms", "Byzantine_Quilted_Cuirass",
            "Byzantine_Mail_Gorget", "Byzantine_Padded_Sleeve_L", "Byzantine_Padded_Sleeve_R", "Hip_Quiver_Strap",
            "Sentinel_Shield_Back")
WEIGHTS_FROM = ("CC0_Head_Only", "Male_Peasant_Body", "Byzantine_Quilted_Cuirass", "Byzantine_Mail_Gorget",
                "Byzantine_Padded_Sleeve_L", "Byzantine_Padded_Sleeve_R")
SMOOTH_WEIGHTS = 4
BLEND = (0.10, 0.40)
SAMPLE = 0.004                     # m between the body's samples
SLICE = 0.008                      # m: a column feels the body this near its plane


def _surface(co, tr, spacing):
    co, tr = np.asarray(co), np.asarray(tr)
    a, b, c = co[tr[:, 0]], co[tr[:, 1]], co[tr[:, 2]]
    longest = np.max([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1), np.linalg.norm(a - c, axis=1)], axis=0)
    n = np.maximum(1, np.ceil(longest / spacing)).astype(int)
    out = [co]
    for k in np.unique(n):
        sel = n == k
        ij = np.array([(i, j) for i in range(k + 1) for j in range(k + 1 - i)], float) / k
        out.append((a[sel][:, None, :] + ij[None, :, :1] * (b[sel] - a[sel])[:, None, :]
                    + ij[None, :, 1:] * (c[sel] - a[sel])[:, None, :]).reshape(-1, 3))
    return np.vstack(out)


def _evaluated(obj, Winv):
    """An object's evaluated vertices and triangles in armature space, and whether they are its own vertices."""
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    me.calc_loop_triangles()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    M = np.array(Winv @ ev.matrix_world)
    co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    tr = np.empty(len(me.loop_triangles) * 3, dtype=np.int64)
    me.loop_triangles.foreach_get("vertices", tr)
    same = len(me.vertices) == len(obj.data.vertices)
    ev.to_mesh_clear()
    return co, tr.reshape(-1, 3), same


def band_outside(f):
    """The band's outer face's distance from the helmet's axis (m, fitted helmet frame) every 2 deg: the first surface
    a ray meets coming in from outside, SKIRT["top"] above the rim."""
    from mathutils.bvhtree import BVHTree
    P = deform(np.array([v.co[:] for v in model().vertices]), f)
    tree = BVHTree.FromPolygons(P.tolist(), [p.vertices[:] for p in model().polygons])
    out = []
    for phi in np.arange(0.0, 360.0, 2.0):
        a = math.radians(phi)
        d = Vector((math.sin(a), -math.cos(a), 0.0))
        hit = tree.ray_cast(d * 0.4 + Vector((0.0, 0.0, SKIRT["top"])), -d, 0.4)
        out.append(0.4 - hit[3] if hit[0] is not None else np.nan)
    return np.array(out)


def _length(phi):
    """The skirt's length at angle phi (deg from his front): the front edges', the sides' and the back's, eased."""
    front, side, back = SKIRT["length_m"]
    d = abs(((phi + 180.0) % 360.0) - 180.0)            # 0 front .. 180 back
    if d <= 90.0:
        t = min(max((d - SKIRT["front_deg"]) / (90.0 - SKIRT["front_deg"]), 0.0), 1.0)
        return front + (side - front) * (0.5 - 0.5 * math.cos(math.pi * t))
    t = (d - 90.0) / 90.0
    return side + (back - side) * (0.5 - 0.5 * math.cos(math.pi * t))


def _clear(t):
    """The leather's inner face's least distance from the body at `t` of the way down: CLEAR_TOP at the band easing
    to CLEAR by a third of the way."""
    b = min(max(t / 0.3, 0.0), 1.0)
    return SKIRT["clear_top"] + (SKIRT["clear"] - SKIRT["clear_top"]) * b * b * (3 - 2 * b)


def _curtain(rig, f):
    """The curtain's outer face (armature space, the design pose) as a grid [row, column, xyz], every column split
    into the same number of rows (each row the same share of its column's length); with the body's samples."""
    Winv = rig.matrix_world.inverted()
    H = Winv @ head_frame(rig) @ placement(f)            # the fitted helmet frame in armature space
    band = band_outside(f)
    centre = H @ Vector((0.0, 0.0, 0.0))
    pts = []
    for name in DRAPE_ON:                                # (shown or not: each is worn in some state)
        o = bpy.data.objects.get(name)
        if o is None:
            continue
        co, tr, _same = _evaluated(o, Winv)
        keep = co[:, 2] > centre.z - 0.40
        idx = np.nonzero(keep)[0]
        remap = np.full(len(co), -1)
        remap[idx] = np.arange(len(idx))
        tr = tr[keep[tr].all(axis=1)]
        pts.append(_surface(co[idx], remap[tr], SAMPLE))
    body = np.vstack(pts)
    rel = body - np.array(centre)
    up = Vector((0.0, 0.0, 1.0))
    n_cols = SKIRT["cols"]
    lo, hi = SKIRT["front_deg"], 360.0 - SKIRT["front_deg"]
    phis = [lo + (hi - lo) * j / (n_cols - 1) for j in range(n_cols)]
    n_rows = int(math.ceil(max(SKIRT["length_m"]) / SKIRT["step"])) + 1
    lean = math.radians(SKIRT["flare_deg"])
    G = np.zeros((n_rows, n_cols, 3))
    for j, phi in enumerate(phis):
        a = math.radians(phi)
        b = band[int(round(phi / 2.0)) % len(band)] + SKIRT["off_band"]
        top = H @ Vector((math.sin(a) * b, -math.cos(a) * b, SKIRT["top"]))
        u = Vector((top.x - centre.x, top.y - centre.y, 0.0))
        r = u.length
        u.normalize()
        across = up.cross(u)
        lat, out = rel @ np.array(across), rel @ np.array(u)
        near = (np.abs(lat) < SLICE) & (out > 0.0)
        o_n, z_n = out[near], body[near, 2]
        z = top.z
        ds = _length(phi) / (n_rows - 1)
        G[0, j] = (centre.x + u.x * r, centre.y + u.y * r, z)
        for i in range(1, n_rows):
            off = _clear(i / (n_rows - 1)) + SKIRT["thick"]

            def need(zz):
                sel = (z_n <= zz + 0.004) & (z_n >= zz - 0.004 - SKIRT["thick"])
                return float(o_n[sel].max()) + off if sel.any() else 0.0
            zz, rr = z - ds * math.cos(lean), r + ds * math.sin(lean)
            for _ in range(4):
                nd = need(zz)
                if nd <= rr:
                    break
                dr = nd - r
                if dr >= ds:                               # the body is flat here: step out along it
                    rr, zz = r + ds, z
                    break
                rr, zz = nd, z - math.sqrt(ds * ds - dr * dr)
            r, z = rr, zz
            G[i, j] = (centre.x + u.x * r, centre.y + u.y * r, z)
    return G, body, phis, centre


def _smooth_rows(G, sigma):
    """Each row smoothed across the columns (the end columns weigh only what is beside them)."""
    if sigma <= 0:
        return G
    half = int(math.ceil(3 * sigma))
    ker = np.exp(-0.5 * (np.arange(-half, half + 1) / sigma) ** 2)
    out = G.copy()
    n = G.shape[1]
    for j in range(n):
        idx = np.arange(j - half, j + half + 1)
        ok = (idx >= 0) & (idx < n)
        w = ker[ok] / ker[ok].sum()
        out[:, j] = (G[:, idx[ok]] * w[None, :, None]).sum(axis=1)
    return out


def _push_out(G, body):
    """Every point of the outer face at least its row's clearance and the leather's thickness off the body's
    samples, moved away from the nearest (mostly sideways). Returns the largest move (m)."""
    from mathutils.kdtree import KDTree
    kd = KDTree(len(body))
    for i, p in enumerate(body):
        kd.insert(p, i)
    kd.balance()
    moved = 0.0
    n_rows = G.shape[0]
    for i in range(n_rows):
        want = _clear(i / (n_rows - 1)) + SKIRT["thick"]
        for j in range(G.shape[1]):
            p = Vector(G[i, j])
            for _ in range(8):
                q, _k, d = kd.find(p)
                if d >= want:
                    break
                away = p - q
                away.z *= 0.3
                if away.length < 1e-7:
                    break
                p = p + away.normalized() * (want - d + 1e-4)
            moved = max(moved, (p - Vector(G[i, j])).length)
            G[i, j] = p
    return moved


def _normals(G, centre):
    """The outer face's normals, out from the helmet's axis."""
    t_r = np.gradient(G, axis=0)
    t_c = np.gradient(G, axis=1)
    n = np.cross(t_r, t_c)
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
    radial = G - np.array(centre)
    radial[..., 2] = 0.0
    flip = (n * radial).sum(axis=2) < 0
    n[flip] *= -1
    return n


def _shell(G, N, thick, rows_of):
    """A leather shell on the grid G (rows x columns, outer face) with normals N: its inner face `thick` in, its
    edges closed; column j has rows_of[j] + 1 rows. Returns (vertices, faces, row of each vertex)."""
    n_c = G.shape[1]
    verts, faces, rows = [], [], []
    index = {}
    for layer, off in ((0, 0.0), (1, -thick)):
        for j in range(n_c):
            for i in range(rows_of[j] + 1):
                index[(layer, i, j)] = len(verts)
                verts.append(tuple(G[i, j] + N[i, j] * off))
                rows.append(i)

    def quad(a, b, c, d):                     # outer face out (a, d, c, b), inner face in
        faces.append([index[(0,) + a], index[(0,) + d], index[(0,) + c], index[(0,) + b]])
        faces.append([index[(1,) + a], index[(1,) + b], index[(1,) + c], index[(1,) + d]])
    for j in range(n_c - 1):
        n = min(rows_of[j], rows_of[j + 1])
        for i in range(n):
            quad((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))
        long_j = j if rows_of[j] > rows_of[j + 1] else j + 1
        for i in range(n, max(rows_of[j], rows_of[j + 1])):  # a longer column's rows fanned onto the other's foot
            short = (n, j + 1 if long_j == j else j)
            tri = [(i, long_j), (i + 1, long_j), short] if long_j == j else [(i, long_j), short, (i + 1, long_j)]
            faces.append([index[(0,) + t] for t in tri])
            faces.append([index[(1,) + t] for t in reversed(tri)])
    loop = [(i, 0) for i in range(rows_of[0] + 1)]
    loop += [(rows_of[j], j) for j in range(1, n_c)]
    loop += [(i, n_c - 1) for i in range(rows_of[n_c - 1] - 1, -1, -1)]
    loop += [(0, j) for j in range(n_c - 2, 0, -1)]
    for k in range(len(loop)):
        a, b = loop[k], loop[(k + 1) % len(loop)]
        if a != b:
            faces.append([index[(0,) + a], index[(0,) + b], index[(1,) + b], index[(1,) + a]])
    return verts, faces, rows


def _lappets(G):
    """The curtain cut into LAPPETS["count"] strips: each its own grid sampled across the curtain (between its
    columns), its sides drawn in toward the foot to open GAP between strips, and its foot rounded (its outer columns
    end sooner). Returns [(grid, rows_of)]."""
    n_r, n_c = G.shape[:2]
    count, gap, m = LAPPETS["count"], LAPPETS["gap_m"], LAPPETS["cols"]
    span = (n_c - 1) / count
    step = float(np.linalg.norm(G[-1, n_c // 2] - G[-2, n_c // 2]))
    out = []
    for k in range(count):
        mid, half = (k + 0.5) * span, span / 2.0
        grid = np.zeros((n_r, m, 3))
        rows_of = []
        foot_half = None
        for q in range(m):
            u = -1.0 + 2.0 * q / (m - 1)
            for i in range(n_r):
                t = i / (n_r - 1)
                j0 = int(np.clip(np.floor(mid - half), 0, n_c - 2))
                j1 = int(np.clip(np.ceil(mid + half), 1, n_c - 1))
                width = float(np.linalg.norm(G[i, j1] - G[i, j0])) or 1e-6
                inset = min(0.45, (gap / 2.0) * t ** 1.5 / (width / 2.0))
                c = float(np.clip(mid + u * half * (1.0 - inset), 0.0, n_c - 1.0))
                a = int(min(np.floor(c), n_c - 2))
                w = c - a
                grid[i, q] = G[i, a] * (1 - w) + G[i, a + 1] * w
                if i == n_r - 1 and q == 0:
                    foot_half = width / 2.0 * (1.0 - inset)
            rows_of.append(0)
        rise = max(1, int(round(foot_half / max(step, 1e-6))))
        for q in range(m):
            u = -1.0 + 2.0 * q / (m - 1)
            rows_of[q] = n_r - 1 - int(round(rise * (1.0 - math.sqrt(max(0.0, 1.0 - u * u)))))
        out.append((grid, np.array(rows_of)))
    return out


def _weights(verts, faces, rows, n_rows, rig, Winv):
    """Per vertex: at the band the Head bone's; down the leather, more and more the weights of the body under it:
    the nearest point of WEIGHTS_FROM's surfaces (his head mesh's neck, his body's collar and shoulders, the coat),
    its triangle's weights blended to it, in the design pose; then smoothed over the leather (SMOOTH_WEIGHTS passes,
    each vertex toward its neighbours'), so it moves as the skin under it does, without a step where one surface gives
    way to the next. The blend from the Head bone runs over BLEND of the way down."""
    from mathutils.bvhtree import BVHTree
    from mathutils.geometry import barycentric_transform
    co_all, tri_all, vw = [], [], []
    for name in WEIGHTS_FROM:
        o = bpy.data.objects.get(name)
        if o is None:
            continue
        co, tr, same = _evaluated(o, Winv)
        if not same:
            continue
        names = {g.index: g.name for g in o.vertex_groups}
        base = len(co_all)
        co_all.extend(co.tolist())
        tri_all.extend((tr + base).tolist())
        for v in o.data.vertices:
            vw.append({names[g.group]: g.weight for g in v.groups
                       if g.weight > 1e-4 and names[g.group] in rig.pose.bones})
    bvh = BVHTree.FromPolygons(co_all, tri_all, all_triangles=True)
    under = []
    for v in verts:
        loc, _n, fi, _d = bvh.find_nearest(Vector(v))
        a, b, c = tri_all[fi]
        A, B, C = Vector(co_all[a]), Vector(co_all[b]), Vector(co_all[c])
        # the point's barycentric weights: its image in a unit triangle
        u = barycentric_transform(loc, A, B, C, Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
        s = [max(0.0, u.x), max(0.0, u.y), max(0.0, u.z)]
        tot = sum(s) or 1.0
        w = {}
        for vid, x in zip((a, b, c), s):
            for n, y in vw[vid].items():
                w[n] = w.get(n, 0.0) + y * x / tot
        tot = sum(w.values()) or 1.0
        under.append({n: y / tot for n, y in w.items()})
    # smoothed over the leather's own surface
    nbrs = [set() for _ in verts]
    for face in faces:
        for k in range(len(face)):
            a, b = face[k], face[(k + 1) % len(face)]
            nbrs[a].add(b)
            nbrs[b].add(a)
    for _ in range(SMOOTH_WEIGHTS):
        nxt = []
        for i, w in enumerate(under):
            acc = dict(w)
            for j in nbrs[i]:
                for n, y in under[j].items():
                    acc[n] = acc.get(n, 0.0) + y
            tot = sum(acc.values()) or 1.0
            nxt.append({n: y / tot for n, y in acc.items()})
        under = nxt
    out = []
    for w_u, i in zip(under, rows):
        t = i / max(1, n_rows - 1)
        b = min(max((t - BLEND[0]) / (BLEND[1] - BLEND[0]), 0.0), 1.0)
        b = b * b * (3 - 2 * b)
        w = {n: b * x for n, x in w_u.items() if b * x > 1e-5}
        w[BONE] = w.get(BONE, 0.0) + (1.0 - b)
        out.append(w)
    return out


def _unskin(verts, weights, rig):
    """The design pose's points taken back to the rig's rest: each through the inverse of its bones' blended
    deformation (the Armature modifier's linear blend, armature space)."""
    mats = {}
    out = []
    for p, w in zip(verts, weights):
        M = np.zeros((4, 4))
        for name, x in w.items():
            if name not in mats:
                pb = rig.pose.bones[name]
                mats[name] = np.array(pb.matrix @ pb.bone.matrix_local.inverted())
            M += x * mats[name]
        q = np.linalg.solve(M, np.array([p[0], p[1], p[2], 1.0]))
        out.append(tuple(q[:3] / q[3]))
    return out


def skirt(rig, f, kind=None):
    """The leather skirt (SKIRT, LAPPETS), built with the rig in DESIGN and bound to it. Returns the new object."""
    kind = kind or SKIRT_KIND
    Winv = rig.matrix_world.inverted()
    G, body, _phis, centre = _curtain(rig, f)
    G = _smooth_rows(G, SKIRT["smooth_cols"])
    moved = _push_out(G, body)
    n_rows = G.shape[0]
    pieces = [(G, np.full(G.shape[1], n_rows - 1))] if kind != "lappets" else _lappets(G)
    verts, faces, rows = [], [], []
    for grid, rows_of in pieces:
        v, fc, r = _shell(grid, _normals(grid, centre), SKIRT["thick"], rows_of)
        base = len(verts)
        verts += v
        faces += [[base + i for i in face] for face in fc]
        rows += r
    weights = _weights(verts, faces, rows, n_rows, rig, Winv)
    rest = _unskin(verts, weights, rig)
    me = bpy.data.meshes.new(SKIRT_NAME + "_Mesh")
    me.from_pydata(rest, [], faces)
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    share = me.attributes.new("skirt_t", "FLOAT", "POINT")        # (how far down the leather: 0 band, 1 foot)
    share.data.foreach_set("value", [r / max(1, n_rows - 1) for r in rows])
    mat = bpy.data.materials.get(SKIRT_NAME) or bpy.data.materials.new(SKIRT_NAME)
    lin = tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in SKIRT["colour"])
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
    bsdf.inputs["Roughness"].default_value = SKIRT["roughness"]
    mat.diffuse_color = (*lin, 1.0)
    mat.roughness = SKIRT["roughness"]
    me.materials.append(mat)
    obj = bpy.data.objects.new(SKIRT_NAME, me)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = rig
    obj.matrix_parent_inverse = Matrix()
    obj.matrix_basis = Matrix()
    groups = {}
    for vi, w in enumerate(weights):
        for name, x in w.items():
            if x <= 1e-5:
                continue
            if name not in groups:
                groups[name] = obj.vertex_groups.new(name=name)
            groups[name].add([vi], x, "REPLACE")
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = rig
    obj["skirt_kind"] = kind
    obj["skirt_pushed_mm"] = round(moved * 1000, 2)
    return obj


def _pose(rig, action, frame, turn=0.0):
    """The rig in `action` at `frame`, then held there without the action and his head turned `turn` deg more to his
    left over his chest (half at the neck, half at the head, about each bone's own axis)."""
    ad = rig.animation_data_create()
    for track in ad.nla_tracks:
        track.mute = True
    ad.action = bpy.data.actions[action]
    ad.action_slot = ad.action.slots[0]
    bpy.context.scene.frame_set(frame)
    basis = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    ad.action = None
    for name, m in basis.items():
        rig.pose.bones[name].matrix_basis = m
    for name in ("neck_01", BONE):
        pb = rig.pose.bones[name]
        pb.matrix_basis = pb.matrix_basis @ Matrix.Rotation(math.radians(turn / 2.0), 4, "Y")
    bpy.context.view_layer.update()


def head_turn(rig):
    """His head's turn over his chest (deg, to his left +) against the rig's rest."""
    R0 = (rig.data.bones["spine_03"].matrix_local.inverted() @ rig.data.bones[BONE].matrix_local).to_3x3()
    R = (rig.pose.bones["spine_03"].matrix.inverted() @ rig.pose.bones[BONE].matrix).to_3x3()
    f0, f1 = R0 @ Vector((0.0, 0.0, 1.0)), R @ Vector((0.0, 0.0, 1.0))
    return math.degrees(math.atan2(f1.x, f1.z) - math.atan2(f0.x, f0.z))


# --------------------------------------------------------------------------- on and off

def install(skirt_kind=None):
    """The helmet and its skirt on the open Sentinel_Actions.blend (after hip_quiver.install: the skirt lies over the
    strap), his helmet hidden. Returns what changed."""
    rig = bpy.data.objects.get(RIG)
    if rig is None or "helmet" in _STATE:
        return []
    f = fit()
    me = fitted_mesh(f)
    for m in me.materials:
        steel(m)
    obj = bpy.data.objects.new(NAME, me)
    bpy.context.scene.collection.objects.link(obj)
    place(obj, rig)
    _STATE["helmet"] = obj.name
    old = bpy.data.objects.get(HELMET)
    if old is not None:
        _STATE["hidden"] = (old.hide_render, old.hide_viewport)
        old.hide_render = old.hide_viewport = True
    # the skirt, built in the design pose; then everything put back as found
    scene = bpy.context.scene
    ad = rig.animation_data
    action = ad.action if ad else None
    slot = ad.action_slot if ad else None
    mutes = [t.mute for t in ad.nla_tracks] if ad else []
    frame = scene.frame_current
    pose = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    _pose(rig, *DESIGN, turn=DESIGN_TURN)
    turned = head_turn(rig)
    s = skirt(rig, f, skirt_kind)
    s["design_head_turn_deg"] = round(turned, 1)
    _STATE["skirt"] = s.name
    ad = rig.animation_data
    ad.action = action
    if action is not None and slot is not None:
        ad.action_slot = slot
    for t, m in zip(ad.nla_tracks, mutes):
        t.mute = m
    scene.frame_set(frame)
    for name, m in pose.items():
        rig.pose.bones[name].matrix_basis = m
    bpy.context.view_layer.update()
    return [NAME, s.name]


def uninstall():
    for key in ("helmet", "skirt"):
        obj = bpy.data.objects.get(_STATE.get(key, ""))
        if obj is not None:
            me = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if me.users == 0:
                bpy.data.meshes.remove(me)
    mat = bpy.data.materials.get(SKIRT_NAME)
    if mat is not None and mat.users == 0:
        bpy.data.materials.remove(mat)
    old = bpy.data.objects.get(HELMET)
    if old is not None and "hidden" in _STATE:
        old.hide_render, old.hide_viewport = _STATE["hidden"]
    _STATE.clear()


