"""Private Border Rider idle on the current Cataphract horse. Never saves inputs."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parents[2]
REPO = ART.parent
sys.path[:0] = [str(ART / 'cataphract' / 'b3'), str(ART / 'border_rider'),
               str(ART / 'border_rider_warrior'), str(ART / 'horse'),
               str(ART / 'hoplite' / 'sprites')]
import cat_horse
import horse_common as hc
hc.append_horse = cat_horse.append_horse
import br_common as br
import build_mounted as bm
import build_idle_death as bid
import render_review as rr
import chi_rho_shield as cs
import warrior
import render_sprites as rs

OUT = HERE / '_work'
CFG = json.loads((ART / 'hoplite' / 'sprites' / 'sprite_config.json').read_text())
BASE = ART / 'shared_humanoid' / 'candidates' / 'uniform_scale' / 'Byzantine_Spearman_UniformScale_CANDIDATE.blend'
CAMERAS = {
    'front': Vector((0, 1, -.35)),
    'side': Vector((-1, 0, -.35)),
    'back': Vector((0, -1, -.35)),
    'three_quarter': Vector((-.85, 1, -.55)),
    'game': Vector((0, 1, -math.tan(math.radians(30)))),
}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def apply(stage, f):
    sc, kit = stage.sc, stage.kit
    sc.tt.rotation_euler.z = 0
    stage.horse_pose(f['action'], f['frame'])
    stage.apply(f['pose'])
    stage.bow.matrix_world = sc.tt.matrix_world @ f['bow_m']
    kit['spear'].matrix_basis = f['spear']
    kit['strap'].hide_render = False
    bm.set_strap(kit['strap'], f['strap'])
    bm.set_reins(kit['reins'], f['reins'])
    stage.arrow.hide_render = True
    bpy.context.view_layer.update()
    rr.carry_for('idle')
    push = warrior.drape(sc, kit)
    bpy.context.view_layer.update()
    return push

def render(stage, cam, view, p, filename, size):
    stage.sc.tt.rotation_euler.z = hc.facing_turn(1) if view == 'game' else 0
    bpy.context.view_layer.update()
    hc.gk.aim_camera(cam, Vector((0, 0, 1.40)), CAMERAS[view], 3.9)
    hc.gk.render_png(cam, filename, (size, size))
    stage.sc.tt.rotation_euler.z = 0
    bpy.context.view_layer.update()

def main():
    mode = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'proof'
    assert mode in ('proof', 'loop')
    OUT.mkdir(parents=True, exist_ok=True)
    source_paths = [BASE, cat_horse.PROOF, Path(cat_horse.__file__), Path(br.__file__),
                    Path(bm.__file__), Path(bid.__file__), Path(rr.__file__), Path(warrior.__file__),
                    Path(cs.__file__), warrior.FILE, br.DATA / 'mounted.json',
                    ART / 'hoplite' / 'sprites' / 'sprite_config.json', Path(__file__)]
    frozen = {str(p.relative_to(REPO)): sha(p) for p in source_paths}
    rr.wear_on_build(shield=True, team=cs.RED)
    stage = bid.Stage()
    warrior.build_parts()
    frames, sway = bid.idle_props(stage, bid.idle_frames(stage))
    checks = []
    for f in frames:
        push = apply(stage, f)
        horse_tree = bm.tree_of([stage.sc.horse_mesh])
        bow_hits = bm.bow_crossings(stage.bow, stage.bow.matrix_world, [horse_tree])
        shield_hits = rr.shield_crossings(rr._SCENE['shields']['saddle'])
        low = float(hc.ac.world_mesh(stage.sc.horse_mesh)[0][:, 2].min())
        checks.append({'phase': f['p'], 'bow_horse_triangle_pairs': bow_hits,
                       'shield_triangle_pairs': shield_hits, 'drape_push_m': float(push),
                       'horse_lowest_m': low, 'arm_leg_solve': f['rep']})
    rs.setup_render(CFG, 16)
    rs.setup_lights(CFG, CFG['lighting']['preset'])
    bpy.context.scene.render.threads = 2
    cam = hc.gk.ensure_camera('SharedMountReview_Camera')
    if mode == 'proof':
        apply(stage, frames[0])
        for view in ('front', 'side', 'back', 'three_quarter'):
            render(stage, cam, view, 1, OUT / f'proof_{view}.png', 560)
    else:
        for f in frames:
            apply(stage, f)
            for view in ('game', 'three_quarter'):
                dest = OUT / view / f'{f["p"]:02d}.png'
                dest.parent.mkdir(exist_ok=True)
                render(stage, cam, view, f['p'], dest, 360)
            print('## rendered phase', f['p'], flush=True)
    for relative, expected in frozen.items():
        assert sha(REPO / relative) == expected, f'Input changed: {relative}'
    report = {'mode': mode, 'horse': cat_horse.BODY, 'horse_source': str(cat_horse.PROOF.relative_to(REPO)),
              'source_sha256': frozen, 'source_files_unchanged': True,
              'phases_checked': len(checks), 'checks': checks,
              'idle_table': bid.IDLE_TABLE, 'entry_duration_ms': 150,
              'renderer': 'Cycles; sprite config lighting; red team tint',
              'author_approval': 'pending', 'installed': False,
              'limitations': ['No fresh eight-facing rendered loop review yet.',
                              'No full joint-limit, rein contact, containment or continuous collision audit.',
                              'Independent rider/horse sprite layer composition not tested in this combined review.']}
    (OUT / f'{mode}_report.json').write_text(json.dumps(report, indent=2), encoding='utf8')
    print('## review report', OUT / f'{mode}_report.json', flush=True)

if __name__ == '__main__':
    main()
