"""Three team-coloured lance ornaments for the R42 Arabic lance (render-time builders).

A  swallow-tailed pennon: team field, ivory hoist band of gold eight-point stars (khatam), gold edge line.
B  long tapered streamer: team field, ivory centre stripe of gold lozenges, gold hoist binding.
C  silk tassel: team strands under a gold knop and wrap, hung from the shaft below the socket collar.

Lance frame (design_r42/build.py): local +Z to the tip, shaft to z 2.62 (radius ~.011), lower socket collar
z 2.58-2.595. Every ornament sits below z 2.575. Team colour is an RGB node named PENNON_TEAM whose value
starts at the costume's red (.32,.045,.065), so team_tint treats it exactly like the cloth.
Ivory and gold-thread colours are the costume's R18 accents.
"""
import bpy, math, random
import numpy as np
from mathutils import Vector

PENNON_TEAM = 'Pennon_Team_Color'
TEAM_RED = (.32, .045, .065)
IVORY, GOLD_THREAD = (.72, .68, .58), (.52, .33, .07)
TOP_Z = 2.565


def _frame(lance):
    m = lance.matrix_world
    axis = (m.to_3x3() @ Vector((0, 0, 1))).normalized()
    trail = Vector((0, 1, -.35))                       # behind the rider (he faces -Y), drooping a little
    trail = (trail - trail.dot(axis) * axis).normalized()
    return m, axis, trail, axis.cross(trail).normalized()


def _mask_image(name, w_m, h_m, painter, ppm=700):
    w, h = max(8, int(w_m * ppm)), max(8, int(h_m * ppm))
    x = (np.arange(w) + .5) / ppm; y = (np.arange(h) + .5) / ppm
    X, Y = np.meshgrid(x, y)                           # metres: X along the fly, Y along the hoist (bottom = 0)
    ivory, gold = painter(X, Y)
    px = np.zeros((h, w, 4), np.float32); px[..., 0] = ivory; px[..., 1] = gold; px[..., 3] = 1
    img = bpy.data.images.new(name, w, h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = 'Non-Color'
    img.pixels.foreach_set(px.ravel()); img.pack()
    return img


def _star(X, Y, cx, cy, r):
    """Eight-point star: union of a square and the same square turned 45 degrees."""
    dx, dy = np.abs(X - cx), np.abs(Y - cy)
    sq = np.maximum(dx, dy) < r * .72
    dia = (dx + dy) < r
    return (sq | dia).astype(np.float32)


def _cloth_material(name, mask):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree; bs = nt.nodes['Principled BSDF']
    team = nt.nodes.new('ShaderNodeRGB'); team.name = PENNON_TEAM; team.outputs[0].default_value = (*TEAM_RED, 1)
    mat['team_colour'] = True
    out_col, metal, rough = team.outputs[0], None, None
    if mask is not None:
        uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'PennonUV'
        tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = mask; tex.extension = 'CLIP'
        nt.links.new(uv.outputs[0], tex.inputs['Vector'])
        sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tex.outputs['Color'], sep.inputs[0])
        iv = nt.nodes.new('ShaderNodeMixRGB'); iv.inputs[2].default_value = (*IVORY, 1)
        nt.links.new(sep.outputs['Red'], iv.inputs[0]); nt.links.new(team.outputs[0], iv.inputs[1])
        gd = nt.nodes.new('ShaderNodeMixRGB'); gd.inputs[2].default_value = (*GOLD_THREAD, 1)
        nt.links.new(sep.outputs['Green'], gd.inputs[0]); nt.links.new(iv.outputs[0], gd.inputs[1])
        out_col = gd.outputs[0]
        metal = nt.nodes.new('ShaderNodeMath'); metal.operation = 'MULTIPLY'; metal.inputs[1].default_value = .55
        nt.links.new(sep.outputs['Green'], metal.inputs[0]); nt.links.new(metal.outputs[0], bs.inputs['Metallic'])
        rough = nt.nodes.new('ShaderNodeMapRange'); rough.inputs['To Min'].default_value = .78; rough.inputs['To Max'].default_value = .38
        nt.links.new(sep.outputs['Green'], rough.inputs['Value']); nt.links.new(rough.outputs[0], bs.inputs['Roughness'])
    else:
        bs.inputs['Roughness'].default_value = .5
    # Fabric grain: the costume's packed AI weave (R17), when present, multiplies the colour.
    weave = bpy.data.images.get('Mameluke_AI_Plain_Woven_Overlay_R17')
    if weave is not None and mask is not None:
        uv2 = nt.nodes.new('ShaderNodeUVMap'); uv2.uv_map = 'PennonUV'
        sc = nt.nodes.new('ShaderNodeVectorMath'); sc.operation = 'MULTIPLY'; sc.inputs[1].default_value = (9, 9, 1)
        nt.links.new(uv2.outputs[0], sc.inputs[0])
        wt = nt.nodes.new('ShaderNodeTexImage'); wt.image = weave; nt.links.new(sc.outputs[0], wt.inputs['Vector'])
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(wt.outputs['Color'], bw.inputs[0])
        lift = nt.nodes.new('ShaderNodeMapRange'); lift.inputs['To Min'].default_value = .78; lift.inputs['To Max'].default_value = 1.08
        nt.links.new(bw.outputs[0], lift.inputs['Value'])
        mul = nt.nodes.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1
        nt.links.new(out_col, mul.inputs[1]); nt.links.new(lift.outputs[0], mul.inputs[2]); out_col = mul.outputs[0]
    nt.links.new(out_col, bs.inputs['Base Color'])
    return mat


def _metal(name, rgb, rough=.33):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    b = mat.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = .95; b.inputs['Roughness'].default_value = rough
    return mat


def _link(name, verts, faces, mats, mat_idx=None, uvs=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    for m in mats: me.materials.append(m)
    if mat_idx is not None:
        for p, i in zip(me.polygons, mat_idx): p.material_index = i
    if uvs is not None:
        layer = me.uv_layers.new(name='PennonUV')
        for poly in me.polygons:
            for li, vi in zip(poly.loop_indices, poly.vertices): layer.data[li].uv = uvs[vi]
    for p in me.polygons: p.use_smooth = smooth
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


def _rings(lance, zs, trim_rgb, tag):
    """Thin gold bindings around the shaft at the given local heights."""
    m = lance.matrix_world; verts, faces = [], []
    for z in zs:
        base = len(verts)
        for zz in (z - .006, z + .006):
            for k in range(20):
                a = k * math.tau / 20; verts.append(m @ Vector((.0135 * math.cos(a), .0135 * math.sin(a), zz)))
        for k in range(20):
            faces.append((base + k, base + (k + 1) % 20, base + 20 + (k + 1) % 20, base + 20 + k))
    return _link(f'Mameluke_R46_{tag}_Bindings', verts, faces, [_metal(f'Mameluke_R46_{tag}_Binding_Gold', trim_rgb)])


def _flag(lance, tag, hoist, fly, outline, mask, nu=44, nv=16, amp=.04, waves=1.4):
    m, axis, trail, normal = _frame(lance)
    bottom_z = TOP_Z - hoist
    root = m @ Vector((0, 0, bottom_z))
    root = root + trail * .012                          # start at the shaft surface
    verts, uvs, faces = [], [], []
    for j in range(nv + 1):
        v = j / nv
        for i in range(nu + 1):
            u = i / nu
            U, V = outline(u, v, fly, hoist)            # metres along fly / hoist
            s = U / fly
            wave = amp * s * math.sin(math.tau * (waves * s) + .6) + .4 * amp * s * math.sin(math.tau * 2.3 * s + V * 9)
            droop = .10 * s * s
            p = root + axis * V + trail * U + normal * wave + Vector((0, 0, -droop))
            verts.append(p); uvs.append((U / fly, V / hoist))
    w = nu + 1
    for j in range(nv):
        for i in range(nu):
            faces.append((j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i))
    mat = _cloth_material(f'Mameluke_R46_{tag}_Cloth', mask)
    ob = _link(f'Mameluke_R46_{tag}', verts, faces, [mat], uvs=uvs)
    sol = ob.modifiers.new('cloth thickness', 'SOLIDIFY'); sol.thickness = .0025; sol.offset = 0
    return ob


def swallowtail(lance, trim_rgb):
    hoist, fly, notch, band = .30, .62, .30, .10

    def outline(u, v, fly, hoist):
        reach = 1 - notch * (1 - abs(2 * v - 1))        # tails at top and bottom, V-notch in the middle
        return u * fly * reach, v * hoist

    def paint(X, Y):
        ivory = (X < band).astype(np.float32)
        gold = np.zeros_like(ivory)
        for cy in np.linspace(.0375, hoist - .0375, 4):
            gold = np.maximum(gold, _star(X, Y, band / 2, cy, .030))
        gold = np.maximum(gold, ((X > band) & (X < band + .008)).astype(np.float32))  # gold edge line
        return ivory, gold * 1.0
    mask = _mask_image('Mameluke_R46_A_Swallowtail_Mask', fly, hoist, paint)
    flag = _flag(lance, 'A_Swallowtail_Pennon', hoist, fly, outline, mask)
    rings = _rings(lance, (TOP_Z - hoist + .004, TOP_Z - .004), trim_rgb, 'A')
    return [flag, rings]


def streamer(lance, trim_rgb):
    hoist, fly = .26, 1.00

    def outline(u, v, fly, hoist):
        bottom = .97 * hoist * u                         # top edge straight, lower edge rises to a point
        return u * fly, bottom + v * (hoist - bottom)

    def paint(X, Y):
        bottom = .97 * hoist * (X / fly)
        local_h = np.maximum(hoist - bottom, 1e-4)
        centre = (hoist + bottom) / 2
        half = .11 * local_h + .004
        stripe = (np.abs(Y - centre) < half).astype(np.float32)
        # Gold lozenges along the stripe, every 9 cm, sized to the stripe.
        phase = np.mod(X, .09) - .045
        lozenge = ((np.abs(phase) / (half * 1.6) + np.abs(Y - centre) / (half * .8)) < 1).astype(np.float32)
        binding = (X < .022).astype(np.float32)
        return stripe, np.maximum(lozenge * stripe, binding)
    mask = _mask_image('Mameluke_R46_B_Streamer_Mask', fly, hoist, paint)
    flag = _flag(lance, 'B_Streamer_Pennon', hoist, fly, outline, mask, nu=64, amp=.05, waves=2.0)
    rings = _rings(lance, (TOP_Z - hoist + .004, TOP_Z - .004), trim_rgb, 'B')
    return [flag, rings]


def tassel(lance, trim_rgb, seed=7):
    m = lance.matrix_world; down = Vector((0, 0, -1)); rnd = random.Random(seed)
    tie = m @ Vector((0, 0, TOP_Z - .01))
    gold = _metal('Mameluke_R46_C_Knop_Gold', trim_rgb, .30)
    silk = _cloth_material('Mameluke_R46_C_Tassel_Silk', None)
    # Cord from the shaft to the knop.
    knop_c = tie + down * .062
    verts, faces = [], []

    def tube(p0, p1, r0, r1, seg=6):
        base = len(verts); d = (p1 - p0).normalized()
        a = d.orthogonal().normalized(); b = d.cross(a)
        for p, r in ((p0, r0), (p1, r1)):
            for k in range(seg):
                t = k * math.tau / seg; verts.append(p + (a * math.cos(t) + b * math.sin(t)) * r)
        for k in range(seg):
            faces.append((base + k, base + (k + 1) % seg, base + seg + (k + 1) % seg, base + seg + k))
    tube(tie, knop_c - down * .016, .0028, .0028)
    cord_n = len(faces)
    # Strands: spread from the wrap below the knop.
    top = knop_c + down * .036
    for k in range(44):
        t = k * math.tau / 44 + rnd.uniform(-.05, .05)
        r_top, r_bot = .010 + rnd.uniform(0, .003), .030 + rnd.uniform(-.006, .008)
        length = .19 + rnd.uniform(-.02, .015)
        side = Vector((math.cos(t), math.sin(t), 0))
        p0 = top + side * r_top; p1 = top + down * length + side * r_bot + Vector((0, .012, 0)) * rnd.uniform(0, 1)
        tube(p0, p1, .0022, .0015, 5)
    strands = _link('Mameluke_R46_C_Tassel_Strands', verts, faces, [silk])
    # Knop and the gold wrap at the head of the strands.
    kv, kf = [], []
    for ring in range(9):
        th = math.pi * ring / 8; z = math.cos(th) * .021; r = math.sin(th) * .017
        for k in range(16):
            a = k * math.tau / 16; kv.append(knop_c + Vector((r * math.cos(a), r * math.sin(a), z)))
    for ring in range(8):
        for k in range(16):
            a0 = ring * 16; kf.append((a0 + k, a0 + (k + 1) % 16, a0 + 16 + (k + 1) % 16, a0 + 16 + k))
    base = len(kv)
    for zc in (-.030, -.042):
        for k in range(16):
            a = k * math.tau / 16; kv.append(knop_c + Vector((.0125 * math.cos(a), .0125 * math.sin(a), zc)))
    for k in range(16):
        kf.append((base + k, base + (k + 1) % 16, base + 16 + (k + 1) % 16, base + 16 + k))
    knop = _link('Mameluke_R46_C_Tassel_Knop_Wrap', kv, kf, [gold])
    rings = _rings(lance, (TOP_Z - .004,), trim_rgb, 'C')
    return [strands, knop, rings]


VARIANTS = {'A_swallowtail': swallowtail, 'B_streamer': streamer, 'C_tassel': tassel}
