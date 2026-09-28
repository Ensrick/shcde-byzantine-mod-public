"""The Varangian's helmet: mayconcorreia67's "Medieval Helmet" (CGTrader, Royalty Free License, No AI; gear/NOTES.md),
from import_helmet.py's model.blend, seated on his own head and written to the git-ignored
gear/_source/prepared/varangian_helmet.blend and its sidecar varangian_helmet.json. It is a gear model of its own,
worn with nordwar's armour by gear/armour.py (KEY), so another helmet can take its place without refitting the armour.
Run on art/varangian/Varangian_Core.blend (only read; never saved):
  1. The spectacle guard's eye holes (rays along the helmet's front through the guard, EYE_SCAN) are centred on his
     eyes, the helmet turned as his head is at rest.
  2. Its even scale, the guard's depth in front of his eye centres and its height are searched (SEARCH) until nothing
     of his head, eyes or brows comes through the bowl, bands, guard or rivets (rays from his skull's centre). Of
     the fits with nothing through, the snuggest wins (the smallest scale), then the guard nearest DEPTH.
  3. The bowl, bands, guard and rivets move rigidly with his head (RIGID). The aventail (AVENTAIL: the leather coif
     and its mail rings) hangs from the brow band: rigid with his head down to his chin, then blending to his upper
     spine at its lower edge (BLEND), so it turns with his head and settles on his shoulders; each ring takes one
     weight at its centre, so it stays a ring.
  4. Where his chin or neck comes out through the aventail at rest, the coif and the rings over it are pushed out
     to CLEAR m from him (the head's points, rays from his neck's axis).
  5. The metal at the night's standard METAL (metallic 0.9, roughness 0.3): the bowl, rivets and rings in STEEL
     (the model's own iron, 0.069, reads black under the sprite lights), the bands silver at SILVER (the model's
     white), the guard and its details the model's gold at GOLD of its brightness; toned until only single pixels
     blow out at game scale (the review's 21 armour frames: 10 pixels, none touching another). The coif stays the
     model's leather. Each keeps the model's shading, its colour ramp over ambient occlusion, the occlusion's reach
     scaled with the helmet.

  pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend \
       -Script art/varangian/gear/prepare_helmet.py -Tag prepare_helmet
"""

import json
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

GEAR = Path(__file__).resolve().parent
SRC = GEAR / "_source" / "mayconcorreia_helmet"
MODEL = SRC / "model.blend"                                 # import_helmet.py's reduction of helmet.blend
OUT = GEAR / "_source" / "prepared"
KEY = "varangian_helmet"
SOURCE = {"title": "Medieval Helmet", "author": "mayconcorreia67",
          "profile": "https://www.cgtrader.com/designers/mayconcorreia67",
          "file": "helmet.blend (CGTrader item 5504959, Blender 4.2)", "licence": "CGTrader Royalty Free License (No AI)",
          "url": "https://www.cgtrader.com/free-3d-models/military/armor/medieval-helmet-b68716a9-a16f-4c83-bc6f-3cd5588f147f"}
RIG = "Shared_Humanoid_CC0_Rig"
HEAD_PARTS = ("CC0_Head_Only", "CC0_Eyes", "CC0_Eyebrows")
RIGID = ("Helmet_Steel", "Helmet_Silver", "Helmet_Gold")
AVENTAIL = ("Helmet_Coif", "Helmet_Mail")
# the guard's eye holes, model units: a grid of rays along +y over the guard's front; a hole is a miss with the
# guard on both sides of it along its row and its column
EYE_SCAN = {"x": 0.8, "z": (0.3, 1.2), "step": 0.01}
# the fit: scale as a share of what his eye spacing gives; the guard's depth in front of his eye centres (m); its
# height against them (m)
SEARCH = {"scale": np.arange(0.95, 1.301, 0.01), "forward": np.arange(0.015, 0.0501, 0.005),
          "up": np.arange(-0.015, 0.0151, 0.005)}
DEPTH = 0.025
# the aventail's weights: his Head bone above his chin, blending to BLEND["bone"] at its lower edge
BLEND = {"bone": "spine_03"}
CLEAR = 0.005
METAL = (0.9, 0.3)
SILVER = 0.25                                             # the bands' colour where the model's ramp is white
GOLD = 0.25                                               # the guard's gold: this share of the model's
STEEL = {"Helmet_Steel": (0.20, 0.214, 0.234, 1.0), "Helmet_Mail": (0.22, 0.235, 0.257, 1.0)}   # linear


def mesh_co(me):
    a = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def tris_of(me):
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, dtype=np.int64)
    me.loop_triangles.foreach_get("vertices", t)
    return t.reshape(-1, 3)


def tree(parts):
    """One BVH of (points, triangles) pairs."""
    pts, tris, off = [], [], 0
    for p, t in parts:
        pts.append(p)
        tris.append(t + off)
        off += len(p)
    return BVHTree.FromPolygons(np.vstack(pts).tolist(), np.vstack(tris).tolist(), all_triangles=True)


def load_model():
    with bpy.data.libraries.load(str(MODEL), link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in RIGID + AVENTAIL]
    return {o.name: o for o in dst.objects}


def eye_holes(guard):
    """The guard's two eye-hole centres (model units): the misses enclosed by the guard, per side."""
    t = BVHTree.FromPolygons(mesh_co(guard.data).tolist(), tris_of(guard.data).tolist(), all_triangles=True)
    xs = np.arange(-EYE_SCAN["x"], EYE_SCAN["x"] + 1e-9, EYE_SCAN["step"])
    zs = np.arange(EYE_SCAN["z"][0], EYE_SCAN["z"][1] + 1e-9, EYE_SCAN["step"])
    hit = np.zeros((len(xs), len(zs)), dtype=bool)
    depth = np.full((len(xs), len(zs)), np.nan)
    for i, x in enumerate(xs):
        for j, z in enumerate(zs):
            h = t.ray_cast(Vector((x, -3.0, z)), Vector((0.0, 1.0, 0.0)), 6.0)
            if h[0] is not None:
                hit[i, j], depth[i, j] = True, h[0].y
    holes = []
    for side in (np.nonzero(xs < 0)[0], np.nonzero(xs > 0)[0]):
        sub = hit[side]
        cells = [(side[a], j) for a in range(len(side)) for j in range(len(zs))
                 if not sub[a, j] and sub[:a, j].any() and sub[a + 1:, j].any() and sub[a, :j].any()
                 and sub[a, j + 1:].any()]
        ii, jj = np.array(cells).T
        y = np.nanmean(depth[max(ii.min() - 3, 0):ii.max() + 4, max(jj.min() - 3, 0):jj.max() + 4])
        holes.append(np.array([xs[ii].mean(), y, zs[jj].mean()]))
    return holes


def head_points(rig):
    """His head, eyes and brows at rest (armature space), and his two eye centres."""
    inv = np.array(rig.matrix_world.inverted())
    out = {}
    for name in HEAD_PARTS:
        obj = bpy.data.objects[name]
        m = inv @ np.array(obj.matrix_world)
        out[name] = mesh_co(obj.data) @ m[:3, :3].T + m[:3, 3]
    eyes = out["CC0_Eyes"]
    mid = eyes[:, 0].mean()
    return out, eyes[eyes[:, 0] > mid].mean(0), eyes[eyes[:, 0] <= mid].mean(0)


def fit(rig, model):
    """The seat (step 1-2): scale, depth and height searched; returns the placing function and the fit record."""
    heads, eye_l, eye_r = head_points(rig)
    eyes = (eye_l + eye_r) / 2
    zax = rig.data.bones["Head"].matrix_local.to_3x3().col[2]            # his face's direction at rest
    fwd = np.array([zax.x, zax.y, 0.0])
    fwd /= np.linalg.norm(fwd)
    yaw = math.atan2(fwd[0], -fwd[1])
    turn = np.array(Matrix.Rotation(yaw, 3, "Z"))
    up = np.array([0.0, 0.0, 1.0])
    hole_l, hole_r = sorted(eye_holes(model["Helmet_Gold"]), key=lambda h: -h[0])
    holes = (hole_l + hole_r) / 2
    s_eye = np.linalg.norm(eye_l - eye_r) / np.linalg.norm(hole_l - hole_r)
    rigid = tree([(mesh_co(model[n].data) - holes, tris_of(model[n].data)) for n in RIGID])
    probe = np.vstack(list(heads.values()))
    centre = heads["CC0_Head_Only"][heads["CC0_Head_Only"][:, 2] > eyes[2]].mean(0)

    def pokes(s, d, h):
        anchor = eyes + fwd * d + up * h
        q = ((probe - anchor) @ turn) / s
        c = Vector(((centre - anchor) @ turn) / s)
        rays = q - np.array(c)
        dist = np.linalg.norm(rays, axis=1)
        dirs = rays / np.maximum(dist[:, None], 1e-12)
        n = 0
        for u, r in zip(dirs.tolist(), dist.tolist()):
            hit = rigid.ray_cast(c, Vector(u), r)
            if hit[0] is not None and hit[3] < r - 0.001 / s:
                n += 1
        return n

    trials = []
    for k in SEARCH["scale"]:
        s = k * s_eye
        for d in SEARCH["forward"]:
            for h in SEARCH["up"]:
                trials.append((pokes(s, d, h), round(float(s), 5), abs(d - DEPTH), abs(h), float(d), float(h)))
        if any(t[0] == 0 for t in trials):
            break                                                        # the snuggest scale with nothing through
    trials.sort()
    n, s, _dd, _dh, d, h = trials[0]
    anchor = eyes + fwd * d + up * h

    def place(pts):
        return anchor + ((pts - holes) * s) @ turn.T

    record = {"eye_centres": [np.round(eye_l, 4).tolist(), np.round(eye_r, 4).tolist()],
              "eye_holes_model": [np.round(hole_l, 4).tolist(), np.round(hole_r, 4).tolist()],
              "face_yaw_deg": round(math.degrees(yaw), 2), "scale": round(s, 5), "scale_by_eye_spacing": round(s_eye, 5),
              "guard_forward_m": round(d, 4), "up_m": round(h, 4), "head_points_through": n}
    return place, record, heads, eyes


def clear_aventail(placed, heads, eyes, rig, ring_n):
    """Step 4: push the coif (and each ring over it) out where his head comes through it at rest."""
    coif, coif_t = placed["Helmet_Coif"]
    head = heads["CC0_Head_Only"]
    below = head[head[:, 2] < eyes[2]]
    bones = rig.data.bones
    axis_a = np.array(bones["neck_01"].head_local)
    axis_b = np.array(bones["Head"].tail_local)

    def axis_point(p):
        d = axis_b - axis_a
        t = np.clip((p - axis_a) @ d / (d @ d), 0.0, 1.0)
        return axis_a + t * d

    t = BVHTree.FromPolygons(coif.tolist(), coif_t.tolist(), all_triangles=True)
    through = []
    for p in below:
        c = axis_point(p)
        ray = p - c
        dist = np.linalg.norm(ray)
        if dist < 1e-6:
            continue
        hit = t.ray_cast(Vector(c), Vector(ray / dist), dist + CLEAR)
        if hit[0] is not None:
            through.append((p, c, dist - hit[3] + CLEAR))
    moved = 0
    if through:
        push = np.zeros_like(coif)
        pts = np.array([p for p, _c, _g in through])
        for i, v in enumerate(coif):
            dd = np.linalg.norm(pts - v, axis=1)
            k = dd.argmin()
            if dd[k] < 0.03:
                p, c, gap = through[k]
                out = (v - axis_point(v))
                out /= max(np.linalg.norm(out), 1e-9)
                push[i] = out * gap * (1.0 - dd[k] / 0.03)
        coif += push
        mail, mail_t = placed["Helmet_Mail"]
        ct = BVHTree.FromPolygons((coif - push).tolist(), coif_t.tolist(), all_triangles=True)
        for r in range(len(mail) // ring_n):
            sl = slice(r * ring_n, (r + 1) * ring_n)
            _loc, _n, face, _d = ct.find_nearest(Vector(mail[sl].mean(0)))
            if face is not None:
                mail[sl] += push[coif_t[face]].mean(0)
        moved = int((np.linalg.norm(push, axis=1) > 1e-6).sum())
    return {"head_points_through_aventail": len(through), "coif_vertices_pushed": moved,
            "largest_push_m": round(float(max((g for _p, _c, g in through), default=0.0)), 4)}


def weights(name, pts, chin, bottom, ring_n):
    """(Head weight) per vertex: 1 above his chin, down to 0 at the aventail's lower edge; per ring at its centre."""
    if name not in AVENTAIL:
        return np.ones(len(pts))
    z = pts[:, 2]
    if name == "Helmet_Mail":
        z = np.repeat(pts.reshape(-1, ring_n, 3)[:, :, 2].mean(1), ring_n)
    return np.clip((z - bottom) / max(chin - bottom, 1e-6), 0.0, 1.0)


def material(name, info, s):
    """The part's look: METAL on the metal (the colour ramp over ambient occlusion where the model has one)."""
    src = info[0]
    metal = name != "Helmet_Coif"
    mat = bpy.data.materials.new(f"varangian_helmet_{name.split('_')[1].lower()}")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    top = list(STEEL.get(name, src.get("base", (0.2, 0.2, 0.2, 1.0))))
    if "ramp" in src:
        (p0, c0), (p1, c1) = src["ramp"][0], src["ramp"][-1]
        top = {"Helmet_Silver": [SILVER, SILVER, SILVER, 1.0],
               "Helmet_Gold": [v * GOLD for v in c1[:3]] + [1.0]}.get(name, c1)
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.inputs["Distance"].default_value = src.get("ao_distance", 1.0) * s
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = p0, c0
        ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = p1, top
        nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = top
    bsdf.inputs["Metallic"].default_value = METAL[0] if metal else src.get("metallic", 0.0)
    bsdf.inputs["Roughness"].default_value = METAL[1] if metal else src.get("roughness", 0.5)
    mat.diffuse_color = top
    mat.metallic, mat.roughness = bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value
    mat["gear_model"] = KEY
    return mat, {"colour": [round(v, 3) for v in top[:3]], "metallic": round(mat.metallic, 2),
                 "roughness": round(mat.roughness, 2), "ramp_over_ao": "ramp" in src}


def main():
    rig = bpy.data.objects[RIG]
    model = load_model()
    ring_n = int(model["Helmet_Mail"]["ring_vertices"])
    place, record, heads, eyes = fit(rig, model)
    print(f"## fit {record}", flush=True)
    placed = {n: (place(mesh_co(o.data)), tris_of(o.data)) for n, o in model.items()}
    record.update(clear_aventail(placed, heads, eyes, rig, ring_n))
    head = heads["CC0_Head_Only"]
    face = head[(head[:, 1] < eyes[1] + 0.02) & (head[:, 2] < eyes[2])]   # as far forward as his face, not his neck
    chin = float(face[:, 2].min())                                      # his chin's lowest point, rest
    bottom = float(min(placed[n][0][:, 2].min() for n in AVENTAIL))
    names = [b.name for b in rig.data.bones]
    report = {"key": KEY, "source": SOURCE, "fit": record, "aventail_blend": {"head_above_m": round(chin, 4),
              "to": BLEND["bone"], "at_m": round(bottom, 4)}, "parts": {}}
    objs = []
    for name, o in model.items():
        pts, _t = placed[name]
        me = o.data.copy()
        me.name = f"Varangian_{name}_Mesh"
        me.vertices.foreach_set("co", pts.reshape(-1))
        me.update()
        me.materials.clear()
        mat, look = material(name, json.loads(o["source_materials"]), record["scale"])
        me.materials.append(mat)
        obj = bpy.data.objects.new(f"Varangian_{name}", me)
        w = weights(name, pts, chin, bottom, ring_n)
        g = obj.vertex_groups.new(name="Head")
        for v in np.nonzero(w > 0)[0]:
            g.add([int(v)], float(w[v]), "REPLACE")
        if (w < 1).any():
            g2 = obj.vertex_groups.new(name=BLEND["bone"])
            for v in np.nonzero(w < 1)[0]:
                g2.add([int(v)], float(1 - w[v]), "REPLACE")
        assert "Head" in names and BLEND["bone"] in names
        me["gear_model"] = KEY
        me["gear_source"] = f"{SOURCE['title']} by {SOURCE['author']}, {SOURCE['url']}"
        me["gear_title"], me["gear_author"], me["gear_licence"] = SOURCE["title"], SOURCE["author"], SOURCE["licence"]
        obj["gear_model"] = KEY
        obj["helmet_part"] = "aventail" if name in AVENTAIL else "helmet"
        report["parts"][obj.name] = {"vertices": len(me.vertices), "faces": len(me.polygons), "look": look,
                                     "aventail": name in AVENTAIL}
        objs.append(obj)
        print(f"## {obj.name}: {report['parts'][obj.name]}", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{KEY}.blend"
    bpy.data.libraries.write(str(path), set(objs), fake_user=True, compress=True)
    (OUT / f"{KEY}.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", path, flush=True)


main()
