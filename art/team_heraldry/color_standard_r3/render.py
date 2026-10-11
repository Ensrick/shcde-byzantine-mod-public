"""Run the frozen R1 source route with narrow R3 calibration hooks.

One headless Blender process per unit; old source files and R1 images remain
read-only. This is a source review, not an animation/atlas rebuild.
"""
import importlib.util
import json
import os
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OLD = HERE.parent / 'yellow_r1'
OUT = Path(os.environ.get('R3_REVIEW_OUT', 'C:/CodexArtReviews/team_color_standard_r3/pilot1'))
sys.path.insert(0, str(OLD))
import review_common as c
c.OUT = OUT
spec = importlib.util.spec_from_file_location('color_calibration', HERE / 'materials.py')
cal = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cal)
argv = sys.argv[sys.argv.index('--') + 1:]
unit = argv[0]
mask_only = unit.endswith('Masks')
if mask_only:
    unit = unit[:-5]
    original_render = c.render
    def diagnostic_render(path):
        if path.name == 'regions.png':
            return original_render(path)
        return {'path': str(path), 'sha256': c.sha(path)}
    c.render = diagnostic_render
edits = []


def tag_regions(entries):
    """Add raw diagnostic G=shield/banner, B=cloth; preserve exact team R."""
    swaps = []
    for data, index, region in entries:
        old = data.materials[index]
        clone = old.copy()
        nt = clone.node_tree
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
        assert len(out.inputs['Surface'].links) == 1
        em = out.inputs['Surface'].links[0].from_node
        assert em.type == 'EMISSION', (old.name, 'mask output is not emission')
        color = em.inputs['Color']
        combine = nt.nodes.new('ShaderNodeCombineColor')
        combine.inputs['Green'].default_value = float(region == 'equipment_field')
        combine.inputs['Blue'].default_value = float(region == 'cloth')
        if color.is_linked:
            source = color.links[0].from_socket
            split = nt.nodes.new('ShaderNodeSeparateColor')
            nt.links.new(source, split.inputs[0])
            nt.links.new(split.outputs['Red'], combine.inputs['Red'])
        else:
            combine.inputs['Red'].default_value = color.default_value[0]
        nt.links.new(combine.outputs[0], color)
        data.materials[index] = clone
        swaps.append((data, index, old, clone))
    return swaps


def vanguard_regions(saved, team_materials):
    chosen = set(team_materials)
    entries = [(data, i, 'equipment_field' if mat in chosen else 'cloth')
               for data, mats in saved.items() for i, mat in enumerate(mats)
               if mat and mat.get('team_colour')]
    assert entries
    return tag_regions(entries)


def icon_regions(mask):
    entries = [(o.data, i, 'equipment_field' if mat.name.split('.')[0] == 'IB_Banner_Team' else 'cloth')
               for o, i, mat in mask.slots.values() if mat and mat.get('team_colour')]
    assert entries
    return tag_regions(entries)


def restore_regions(swaps):
    for data, index, old, clone in reversed(swaps):
        data.materials[index] = old
        bpy.data.materials.remove(clone)


def sentinel_baseline(materials):
    """Rejected .16 physical field, with the new ambient contribution off."""
    values = []
    for mat in materials:
        if not mat.node_tree:
            continue
        n = mat.node_tree.nodes.get('Team_Shield_Depth_R65')
        if n:
            s = n.inputs[2]
            values.append((s, tuple(s.default_value)))
            s.default_value = (.16 / .67,) * 3 + (1,)
        for node in mat.node_tree.nodes:
            if node.name.endswith('Sentinel_Field_Ambient_Coverage'):
                s = node.inputs[1]
                values.append((s, s.default_value))
                s.default_value = 0
    return values


def change(code, before, after):
    assert code.count(before) == 1, (unit, before, code.count(before))
    return code.replace(before, after)


def calibrate(name, materials=None, shape=None):
    patches, audit = cal.apply(name, materials, shape)
    if name == 'Vanguard':
        mats = list(materials or [])
        audit['mask_strength'] = cal.full_strength(mats)
    edits.append(audit)
    return patches


if unit == 'Sentinel':
    path = OLD / 'render_sentinel.py'
    code = path.read_text()
    code = change(code, "cfg=json.loads((c.ROOT/'art/hoplite/sprites/sprite_config.json').read_text())",
                  "cfg=json.loads((c.ROOT/'art/hoplite/sprites/sprite_config.json').read_text())\nlight_state=lambda:[{'name':o.name,'parent':o.parent.name if o.parent else None,'energy':o.data.energy,'location':list(o.location),'rotation':list(o.rotation_euler),'color':list(o.data.color),'hidden':o.hide_render} for o in sc.objects if o.type=='LIGHT']\nsaved_lights=light_state()\nrs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset']);c.gpu(24)\n(OUT/'Sentinel_lighting.json').write_text(json.dumps({'saved':saved_lights,'explicit_sprite_setup':light_state()},indent=2)+'\\n')")
    code = change(code, "if pattern not in c.artwork.POLICY['units']['Sentinel']['gold_patterns']:continue", "if pattern != 'chi_rho':continue")
    code = change(code, 'board.data=b.objects[0].data', "board.data=b.objects[0].data\n    (OUT/'Sentinel_board_region.json').write_text(json.dumps({'object':board.name,'mesh':board.data.name,'vertices':len(board.data.vertices),'faces':len(board.data.polygons),'used_materials':sorted({board.data.materials[p.material_index].name for p in board.data.polygons}),'all_slots':[m.name for m in board.data.materials]},indent=2)+'\\n')")
    code = change(code, 'depth.apply(board.data.materials)', "depth.apply(board.data.materials)\n    calibrate('Sentinel',list(dict.fromkeys(board.data.materials[p.material_index] for p in board.data.polygons)))")
    code = change(code, "for view in ('close','native6','native7'):", "for view in ('close', *('native'+str(f) for f in range(8))):")
    code = change(code, "assert len(signals)==1;nt.links.new(signals[0].outputs[0],emit.inputs['Color'])",
                  "assert len(signals)==1\n                    comb=nt.nodes.new('ShaderNodeCombineColor');comb.inputs['Green'].default_value=float(mesh==board.data);comb.inputs['Blue'].default_value=float(mesh!=board.data)\n                    nt.links.new(signals[0].outputs[0],comb.inputs['Red']);nt.links.new(comb.outputs[0],emit.inputs['Color'])")
    code = change(code, "nt.links.new(attr.outputs['Fac'],emit.inputs['Color'])",
                  "comb=nt.nodes.new('ShaderNodeCombineColor');comb.inputs['Blue'].default_value=1\n                    nt.links.new(attr.outputs['Fac'],comb.inputs['Red']);nt.links.new(comb.outputs[0],emit.inputs['Color'])")
    code = change(code, "renders.append(c.render(base/'gold.png'))",
                  "# Matched rejected albedo under the same sprite lights.\n        patches=sentinel_baseline(board.data.materials)\n        c.render(base/'before_gold.png')\n        for socket,value in patches:socket.default_value=value\n        renders.append(c.render(base/'gold.png'))")
    code = change(code, "renders.append(c.render(base/'white.png'))",
                  "patches=sentinel_baseline(board.data.materials)\n        c.render(base/'before_white.png')\n        for socket,value in patches:socket.default_value=value\n        renders.append(c.render(base/'white.png'))")
    if mask_only:
        code = change(code, "masks.append(c.render(base/'mask.png'))", "masks.append(c.render(base/'regions.png'))")
    code = change(code, 'if mat not in clones:', 'clone_key=(mat,mesh==board.data)\n            if clone_key not in clones:')
    code = change(code, 'clones[mat]=copy', 'clones[clone_key]=copy')
    code = change(code, 'mesh.materials[i]=clones[mat]', 'mesh.materials[i]=clones[clone_key]')
elif unit == 'IconBearer':
    path = OLD / 'render_icon_bearer.py'
    code = path.read_text()
    code = change(code, "cam=rs.Camera(cfg);pose=unit.Posing();pose.pose('idle',1,False)", "cam=rs.Camera(cfg);pose=unit.Posing();pose.pose('idle',1,False)\ncalibrate('IconBearer')")
    code = change(code, "for view,angle in [('quarter',-35),('rear',160),('native3',0),('native5',-90)]:", "for view,angle in [('quarter',-35),('rear',160)]+[('native'+str(f),(3-f)*45) for f in range(8)]:")
    if mask_only:
        code = change(code, "mask.apply(visible);sc.view_settings.view_transform='Raw'",
                      "mask.apply(visible);region_swaps=icon_regions(mask);sc.view_settings.view_transform='Raw'")
        code = change(code, "mask_image=c.render(base/'mask.png');mask.restore();sc.view_settings.view_transform='Standard'",
                      "mask_image=c.render(base/'regions.png');restore_regions(region_swaps);mask.restore();sc.view_settings.view_transform='Standard'")
    else:
        code = change(code, "mask_image=c.render(base/'mask.png');mask.restore();sc.view_settings.view_transform='Standard'",
                      "mask_image=c.render(base/'mask.png');region_swaps=icon_regions(mask);c.render(base/'regions.png');restore_regions(region_swaps);mask.restore();sc.view_settings.view_transform='Standard'")
elif unit == 'Vanguard':
    path = OLD / 'render_vanguard_native.py'
    code = path.read_text()
    code = change(code, "for facing in (3,5):", "for facing in range(8):")
    code = change(code, "materials=list(gear.objects['paint'].data.materials) if gear else list(ob.data.materials)",
                  "materials=list(gear.objects['paint'].data.materials) if gear else list(ob.data.materials)\n    team_materials=list(gear.objects['board'].data.materials) if gear else list(ob.data.materials)\n    calibrate('Vanguard',team_materials,shape)")
    if mask_only:
        code = change(code, "sc.view_settings.view_transform='Raw';mask=c.render(base/'mask.png')",
                      "region_swaps=vanguard_regions(saved,team_materials)\n        sc.view_settings.view_transform='Raw';mask=c.render(base/'regions.png');restore_regions(region_swaps)")
elif unit == 'VanguardClose':
    path = OLD / 'render_vanguard.py'
    code = path.read_text()
    code = change(code, "for pattern in c.artwork.POLICY['units']['Vanguard']['gold_patterns']:", "for pattern in ('chi_rho_gold',):")
    code = change(code, "source_sha=c.sha(path)",
                  "team_materials=list(objects['board'].data.materials) if shape=='triangular' else list(materials)\n    calibrate('Vanguard',team_materials,shape)\n    source_sha=c.sha(path)")
else:
    raise ValueError(unit)

exec(compile(code, str(path), 'exec'), {'__file__': str(path), '__name__': '__main__', 'calibrate': calibrate, 'OUT': OUT,
     'vanguard_regions': vanguard_regions, 'icon_regions': icon_regions, 'restore_regions': restore_regions,
     'sentinel_baseline': sentinel_baseline})
OUT.mkdir(parents=True, exist_ok=True)
(OUT / (unit + ('Masks' if mask_only else '') + '_calibration.json')).write_text(json.dumps({'unit': unit,
    'source_adapter_sha256': c.sha(HERE / 'materials.py'), 'edits': edits,
    'parameters': {n: getattr(cal, n) for n in ('HOPLITE_TEAM_GAIN', 'SENTINEL_SHIELD_ALBEDO',
        'SENTINEL_FIELD_AMBIENT_MIX', 'SENTINEL_FIELD_AMBIENT_LINEAR', 'ICON_TEAM_GAIN', 'ICON_BANNER_TEAM_GAIN', 'KITE_TEAM_GAIN', 'TRIANGLE_TEAM_GAIN', 'KITE_PAINT_GRAIN_RETENTION')},
    'status': 'source candidate; unchanged geometry/motion; not exported or installed'}, indent=2) + '\n')
print('CALIBRATED SOURCE REVIEW', unit, flush=True)
