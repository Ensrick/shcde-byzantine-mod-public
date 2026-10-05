"""Smaller Sentinel hand axe for review renders (author, 2026-10-05: "I think the axe is
too big too" / "Make it smaller").

Applied in RAM to the borrowed iedalton axe mesh only; the shared gear modules and
any saved scene are untouched until the author approves a size.

Axe-local frame: haft along +z with the grip at the origin, bit toward +x, head from
z = HEAD_Z0 up. Every vertex's z scales by s (the axe gets shorter, the grip stays in
the fist). Head vertices also scale in x (a shorter bit and poll); thickness (y) and
the haft's cross-section are unchanged, so the calibrated fist still closes on the haft.
"""
HEAD_Z0 = 0.47   # bottom of the head in the original mesh (measured)
SCALE = 0.75     # 80 cm -> 60 cm overall


def apply(ob, s=SCALE):
    """Shrink ob's mesh in place (once per process); returns the scale applied."""
    me = ob.data
    if me.get('r52_axe_scale'):
        return me['r52_axe_scale']
    for v in me.vertices:
        x, y, z = v.co
        if z >= HEAD_Z0:
            x *= s
        v.co = (x, y, z * s)
    me.update()
    me['r52_axe_scale'] = s
    return s


def loop_z(s=SCALE):
    """Height on the haft that sits at the belt (just under the head)."""
    return 0.44 * s
