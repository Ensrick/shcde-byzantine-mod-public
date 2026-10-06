"""Sentinel R59: the belt axe at C hangs lower on the belt.

Author, 2026-10-06, on R58 (C, beside the quiver): "Can we make the axe hanging lower on his belt
in all animations?" R58 hooks the head over the top of the belt. Here the axe drops along its
haft by DROP metres (hung from a short frog at the belt instead of by the head), with the same
cuirass anchor, rake and 75% axe. The R58 checks (walk arm swing, hook swing for stepping legs)
are re-run for the chosen drop.

  blender -b -t 2 --python-exit-code 1 --python r59.py -- compare
  then R58's commands on the lowered axe, outputs here: abduct_scan, curve, check, anchor, render
"""
import importlib.util, json, math, sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location('r59_r58', HERE.parent / 'belt_axe_c_r58/r58.py')
r58 = importlib.util.module_from_spec(sp)
sp.loader.exec_module(r58)
belt, a, root = r58.belt, r58.a, r58.root
MEDIA = Path('D:/CodexArtReviews/sentinel_belt_axe_low_r59')
OUT = MEDIA / 'out'
OUT.mkdir(parents=True, exist_ok=True)
DROPS = (0.0, 0.06, 0.12)
DROP = 0.12     # chosen: the head sits below the belt (6 cm barely showed in the comparison)


def write(name, data):
    (HERE / name).write_text(json.dumps(a.c.shot.plain(data), indent=2) + '\n', encoding='utf-8', newline='\n')


def lowered(w, drop):
    """The axe moved down its own haft (axe-local +z is up the haft toward the head)."""
    return w @ Matrix.Translation(Vector((0.0, 0.0, -drop)))


def compare():
    """Relaxed idle (front, right side, three-quarter) at each drop, plus standing contacts."""
    sen = belt.setup()
    sen.tt.rotation_euler.z = 0
    objs = belt.targets(sen)
    holder, fit = r58.holder_for(sen)
    ob = belt.belt_object(sen)
    root.OUT = OUT
    rows = {}
    for drop in DROPS:
        sen.tt.rotation_euler.z = 0
        p = belt.play(sen, 'Sentinel_Alert_Idle_R39', 0.0)
        sen.rig.animation_data.action = None
        w, _ = holder.world()
        wl = lowered(w, drop)
        rows[str(drop)] = r58.contacts_at(sen, wl, objs)
        m = belt.tt_local(sen, wl)
        f = a.frame(sen, p, 'walk', 0)
        f['phase'] = int(round(drop * 100))
        for view, angle in (('front', 0), ('right', 90), ('quarter', 45)):
            ob.matrix_basis = m
            root.render(sen, f, f'cmp_{view}', angle)
        print('R59 COMPARE', drop, rows[str(drop)], flush=True)
    write('compare.json', {'drops_m': DROPS, 'idle_contacts': rows})


class Low:
    """R58's belt holder, lowered by DROP along the haft."""

    def __init__(self, holder):
        self.h = holder
        self.tri, self.rel = holder.tri, holder.rel @ Matrix.Translation(Vector((0.0, 0.0, -DROP)))

    def world(self, sen=None, trees=None):
        w, piv = self.h.world()
        return lowered(w, DROP), piv


_holder_for = r58.holder_for


def holder_for(sen):
    holder, fit = _holder_for(sen)
    return Low(holder), fit


def use_r59():
    """Run R58's commands with the lowered axe, writing into this folder and media."""
    r58.holder_for = holder_for
    r58.HERE = HERE
    r58.OUT = OUT
    r58.MEDIA = MEDIA


def lowered_loop():
    # The frog hangs from the belt: the hook swing turns about the belt, DROP above the R58 hook point.
    belt.LOOP_Z = belt.axe_scale.loop_z() + DROP


def run(cmd):
    use_r59()
    if cmd in ('check', 'render', 'abduct_scan', 'measure'):
        _orig = r58.holder_for

        def hf(sen):
            out = _orig(sen)
            lowered_loop()       # after the anchor triangle is found at the R52 loop height
            return out
        r58.holder_for = hf
    if cmd == 'anchor':
        sen = belt.setup()
        sen.tt.rotation_euler.z = 0
        holder, fit = holder_for(sen)
        me = bpy.data.objects['Byzantine_Quilted_Cuirass'].data
        write('anchor_low.json', {'fit': r58.FIT, 'drop_m': DROP, 'anchor_triangle': holder.tri, 'rel': holder.rel,
                                  'loop_z': belt.axe_scale.loop_z() + DROP,
                                  'anchor_rest_object_space': [list(me.vertices[i].co) for i in holder.tri],
                                  'cuirass_vertex_count': len(me.vertices), 'axe_scale': belt.axe_scale.SCALE})
        print('R59 ANCHOR', holder.tri, flush=True)
        return
    getattr(r58, cmd)()


def celebrate():
    """The approved R54 celebration (bow-mode kit) with the lowered belt axe: contacts per phase,
    hook swing if a leg meets the haft, and renders (front, right, three-quarter, game)."""
    use_r59()
    sen = belt.setup()
    sen.tt.rotation_euler.z = 0
    objs = belt.targets(sen)
    holder, fit = holder_for(sen)
    sen.rig.animation_data.action = None     # holder_for plays R39; an assigned action would override the pose
    lowered_loop()
    rows = [{k: Matrix(v) for k, v in r.items()} for r in
            json.loads((HERE.parent / 'celebrate_r54/fitted.json').read_text())['basis']]
    ob = belt.belt_object(sen)
    root.OUT = OUT
    out = []
    for k in range(1, 13):
        sen.tt.rotation_euler.z = 0
        p = belt.a.c.br.Pose(sen.rig).fk(rows[k - 1])
        f = a.frame(sen, p, 'walk', k - 1)
        f['phase'] = k
        root.old.show(sen, f)
        bpy.context.view_layer.update()
        w, _ = holder.world()
        rel, before, after, deg = r58.hook_swing(sen, w, objs)
        c = r58.contacts_at(sen, w @ rel, objs)
        out.append({'phase': k, 'hook_swing_deg': deg, 'legs_hard_skirt_rigid': before, 'contacts': c})
        print('R59 CEL', k, deg, before, c, flush=True)
        m = belt.tt_local(sen, w @ rel)
        if '--no-render' not in sys.argv:
            for view, angle in (('front', 0), ('right', 90), ('quarter', 45)):
                ob.matrix_basis = m
                root.render(sen, f, 'cel_' + view, angle)
            ob.matrix_basis = m
            root.render(sen, f, 'cel_game', 45, True)
    write('celebrate.json', {'source': 'celebrate_r54/fitted.json', 'drop_m': DROP, 'rows': out,
                             'coverage': '12 native phases; contacts = (axe/target triangle pairs, axe-local height range)'})


if __name__ == '__main__':
    cmd = sys.argv[sys.argv.index('--') + 1]
    if cmd == 'compare':
        compare()
    elif cmd == 'celebrate':
        celebrate()
    else:
        run(cmd)
