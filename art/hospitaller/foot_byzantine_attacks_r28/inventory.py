"""Read actual saved source rigs and evaluated complete donor motion, without edits."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--rig', required=True)
    p.add_argument('--action')
    p.add_argument('--frames', type=float, nargs=2)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    digest = hashlib.sha256(a.source.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
    sc = bpy.context.scene
    rig = bpy.data.objects[a.rig]
    if a.action:
        assert rig.animation_data and rig.animation_data.action.name == a.action
    bones = {b.name: dict(parent=b.parent.name if b.parent else None,
        rest=[list(r) for r in b.matrix_local], head=list(b.head_local), tail=list(b.tail_local),
        length=b.length, deform=b.use_deform, mode=rig.pose.bones[b.name].rotation_mode,
        constraints=[dict(name=c.name, type=c.type, mute=c.mute, influence=c.influence)
            for c in rig.pose.bones[b.name].constraints]) for b in rig.data.bones}
    props = [o for o in sc.objects if not o.hide_render and o.type == 'MESH']
    rows = []
    start, end = a.frames or [sc.frame_current, sc.frame_current]
    for i in range(round((end - start) * 4) + 1):
        f = start + i / 4
        sc.frame_set(math.floor(f), subframe=f % 1)
        bpy.context.view_layer.update()
        rows.append(dict(frame=f, rig_world=[list(r) for r in rig.matrix_world],
            bones={b.name: [list(r) for r in rig.matrix_world @ b.matrix] for b in rig.pose.bones},
            basis={b.name: [list(r) for r in b.matrix_basis] for b in rig.pose.bones},
            props={o.name: [list(r) for r in o.matrix_world] for o in props
                if any(word in o.name.lower() for word in ('weapon', 'shield', 'sword'))}))
    report = dict(source=str(a.source), sha256=digest, rig=rig.name,
        action=rig.animation_data.action.name if rig.animation_data and rig.animation_data.action else None,
        bones=bones, frames=[start, end], fps=sc.render.fps / sc.render.fps_base,
        visible=[o.name for o in props], rows=rows)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(report, indent=2) + '\n')
    print('INVENTORY', digest, len(bones), len(rows), a.out, flush=True)


if __name__ == '__main__':
    main()
