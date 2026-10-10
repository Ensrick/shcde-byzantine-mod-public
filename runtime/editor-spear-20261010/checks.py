"""Regress artwork defects and inspect the actual native state contract offline."""
import argparse, importlib.util, json, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter, ImageOps
import xml.etree.ElementTree as ET
from render_states import render_states, STATES, masks

def red_residue(im):
    a = np.asarray(im.convert('RGBA')); return int(np.count_nonzero((a[:, :, 3] > 0) & (a[:, :, 3] <= 64) & (a[:, :, 0] > 100) & (a[:, :, 1] < 40) & (a[:, :, 2] < 40)))

def pale_edge(im):
    a = np.asarray(im.convert('RGBA')); solid = Image.fromarray(np.where(a[:, :, 3] > 64, 255, 0).astype('uint8'))
    inner = np.asarray(ImageOps.expand(solid, border=3, fill=0).filter(ImageFilter.MinFilter(7)).crop((3, 3, 63, 73)))
    edge = (a[:, :, 3] > 128) & (inner == 0) & ~masks(im)
    rgb = a[:, :, :3].astype(int)
    return int(np.count_nonzero(edge & (rgb.mean(axis=2) > 130) & ((rgb.max(axis=2) - rgb.min(axis=2)) < 45)))

def check(repo, game, baseline, candidate):
    normal = Image.open(baseline / 'tab_normal.png').convert('RGBA'); source = np.asarray(normal)
    old = Image.open(baseline / 'tab_active.png').convert('RGBA')
    # Author localized the dot to the upper-right spear tip. This actual old
    # pixel belongs to the composited spear, but the old color gate missed it.
    tip = (49, 11)
    before = np.asarray(old)[tip[1], tip[0], :3].astype(int)
    original_tip = source[tip[1], tip[0], :3].astype(int)
    assert masks(normal)[tip[1], tip[0]], 'Reported region is outside actual spear layer'
    assert before[1] < original_tip[1] * .6, 'Baseline does not reproduce recolored spear tip'
    assert red_residue(old) > 0, 'Baseline does not reproduce saturated red residue'
    assert pale_edge(old) < 100, 'Baseline already has required continuous neutral bevel'
    print('RED old actual selected PNG: red fringe=' + str(red_residue(old)) + ', pale neutral edge=' + str(pale_edge(old)))
    generated = render_states(normal)
    for state in STATES:
        im = Image.open(candidate / ('tab_' + state + '.png')).convert('RGBA'); a = np.asarray(im)
        assert im.size == (60, 70) and im.tobytes() == generated[state].tobytes(), 'Candidate differs from source renderer'
        assert np.array_equal(a[:, :, 3], source[:, :, 3]), 'Original alpha/layout changed'
        assert red_residue(im) == 0, 'Red residue remains'
        assert not np.any(a[a[:, :, 3] == 0]), 'Hidden RGB remains'
        if state == 'active':
            expected_tip = np.clip(np.rint(original_tip * 1.09), 0, 255).astype('uint8')
            assert np.array_equal(a[tip[1], tip[0], :3], expected_tip), 'Spear tip still red-tinted'
        if state == 'normal':
            # Actual image interior remains source-identical. No drawn center/boss patch.
            interior = np.asarray(Image.fromarray(source[:, :, 3]).filter(ImageFilter.MinFilter(7))) > 192
            assert np.array_equal(a[:, :, :3][interior], source[:, :, :3][interior]), 'Normal wood/spear interior changed'
    assert pale_edge(Image.open(candidate / 'tab_active.png')) >= 100, 'Neutral selected edge missing'
    print('GREEN four complete assets: exact alpha/layout, clean fringe, unchanged normal interior, complete untinted spear tip and neutral selected bevel')
    try: render_states(Image.new('RGBA', (30, 35)))
    except ValueError: pass
    else: raise AssertionError('Wrong source size accepted')
    # Inspect installed XML, rather than modeling a different radio control.
    path = game / 'BepInEx/plugins/000shcdese/Override/Assets/GUI/XAMLResources/BTN_RADIO_Image.xaml'
    root = ET.parse(path).getroot(); ns = {'p': 'http://schemas.microsoft.com/winfx/2006/xaml/presentation'}
    assert not any(n.tag.split('}')[-1] == 'Ellipse' for n in root.iter()), 'Native template gained a selection dot'
    images = root.findall('.//p:Image', ns)
    assert [n.attrib['Source'] for n in images] == ['{TemplateBinding local:PropEx.Sprite' + str(n) + '}' for n in range(1, 5)]
    triggers = root.findall('.//p:ControlTemplate.Triggers/p:Trigger', ns)
    assert [t.attrib['Property'] for t in triggers] == ['IsMouseOver', 'IsPressed', 'IsChecked', 'IsEnabled']
    samples = []
    for mask in range(16):
        state = {'IsMouseOver': bool(mask & 1), 'IsPressed': bool(mask & 2), 'IsChecked': bool(mask & 4), 'IsEnabled': bool(mask & 8)}
        visible = 'SpriteInactive'
        for t in triggers:
            if state[t.attrib['Property']] == (t.attrib['Value'] == 'True'):
                chosen = [s.attrib['TargetName'] for s in t if s.attrib.get('Property') == 'Visibility' and s.attrib.get('Value') == 'Visible']; assert len(chosen) == 1; visible = chosen[0]
        expected = 'SpriteLocked' if not state['IsEnabled'] else 'SpriteActive' if state['IsChecked'] or state['IsPressed'] else 'SpriteMouseOver' if state['IsMouseOver'] else 'SpriteInactive'
        assert visible == expected; samples.append(visible)
    print('PASS actual native XML: four image states/no added marker, sixteen hover/press/check/enable combinations; static contract only')
    # Run the actual future tab_art build entry with output boundaries redirected.
    tools = repo / 'runtime/units/tools'; sys.path.insert(0, str(tools))
    spec = importlib.util.spec_from_file_location('tab_builder', tools / 'build_editor_menu_art.py'); module = importlib.util.module_from_spec(spec); sys.modules[spec.name] = module; spec.loader.exec_module(module)
    with tempfile.TemporaryDirectory(prefix='spear-tabs-') as d:
        module.OUT = Path(d); module.POLISHED_SHIELD = Path(d) / 'source.png'; module.tab_art()
        for state in STATES:
            rebuilt = Image.open(Path(d) / ('tab_' + state + '.png')).convert('RGBA')
            assert rebuilt.tobytes() == Image.open(candidate / ('tab_' + state + '.png')).convert('RGBA').tobytes(), 'Canonical tab_art rebuild differs'
    print('PASS actual canonical tab_art pipeline reproduces all four corrected assets; unit portrait path untouched')
    return {'redOldFringe': red_residue(old), 'oldPaleEdge': pale_edge(old), 'newPaleEdge': pale_edge(Image.open(candidate / 'tab_active.png')), 'states': 4, 'nativeStateCombinations': 16, 'uiExecuted': False, 'nativeCallsOrGameLaunch': False}

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--repo', required=True); ap.add_argument('--game', required=True); ap.add_argument('--baseline', required=True); ap.add_argument('--candidate', required=True); ap.add_argument('--out', required=True); a = ap.parse_args()
    result = check(Path(a.repo), Path(a.game), Path(a.baseline), Path(a.candidate)); Path(a.out).write_text(json.dumps(result, indent=2) + '\n')
