"""Reproduce R38 vector contours with white flower/border; preserve alpha."""
import ast, hashlib, json, math
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np

R = Path(__file__).resolve().parents[4]
OLD = R / 'art/cataphract/review/hoplite_teardrop_r38'
OUT = R / 'art/cataphract/review/white_flower_r39'
ART = OUT / 'artwork'
ART.mkdir(parents=True, exist_ok=True)
outline = json.loads((OLD / 'outline.json').read_text())
cx, cz = outline['center_xz']; hull = outline['hull_xz']
low, high = outline['bounds_xz']; W, H, S = 1024, 2048, 3
xlo, xhi, zlo, zhi = low[0]-.025, high[0]+.025, low[1]-.025, high[1]+.025
RX, RZ = .279, .5022
shape_recipe = R / 'art/cataphract/candidates/hoplite_teardrop_r38/prepare.py'
hoplite_recipe = R / 'art/hoplite/shield_icon_candidate/patterns_round1/prepare.py'
env = dict(globals())
for path, names in [(shape_recipe, ['radial', 'uv']), (hoplite_recipe, ['ellipse', 'petal', 'artwork'])]:
    nodes = [n for n in ast.parse(path.read_text()).body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert len(nodes) == len(names)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), 'exec'), env)
layers = env['artwork']('flower_border')
image = Image.new('RGBA', (W*S, H*S)); draw = ImageDraw.Draw(image)
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', '<title>White flower and border on Cataphract teardrop; transparent team field</title>']
contents, defs = [], []
for i, (points, fill) in enumerate(layers):
    points = list(map(env['radial'], points)) if i < 4 else [(cx+.64*x, .205+.64*z) for x, z in points]
    pix = [env['uv'](p) for p in points]
    fill = '#ecebdc' if fill else None
    draw.polygon([(x*S, y*S) for x, y in pix], fill=fill or (0, 0, 0, 0))
    coords = ' '.join(f'{x:.4f},{y:.4f}' for x, y in pix)
    if fill is None:
        defs.append(f'<mask id="cut{i}" maskUnits="userSpaceOnUse"><rect width="{W}" height="{H}" fill="white"/><polygon points="{coords}" fill="black"/></mask>')
        contents = [f'<g mask="url(#cut{i})">'+''.join(contents)+'</g>']
    else:
        stroke = ''
        if i >= 4:
            width = .003*.64/(xhi-xlo)*W
            draw.line([(x*S, y*S) for x, y in pix]+[(pix[0][0]*S, pix[0][1]*S)], fill='#151a20', width=max(1, round(width*S)), joint='curve')
            stroke = f' stroke="#151a20" stroke-width="{width:.4f}" stroke-linejoin="round"'
        contents.append(f'<polygon points="{coords}" fill="{fill}"{stroke}/>')
(ART / 'flower_border_white.svg').write_text('\n'.join(svg+['<defs>'+''.join(defs)+'</defs>']+contents+['</svg>']))
image = image.resize((W, H), Image.Resampling.LANCZOS)
assert np.array_equal(np.array(image)[:, :, 3], np.array(Image.open(OLD / 'artwork/flower_border.png'))[:, :, 3])
image.save(ART / 'flower_border_white.png')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
(OUT / 'artwork_receipt.json').write_text(json.dumps({
    'fixed_paint_srgb': '#ecebdc', 'retained_outline_srgb': '#151a20',
    'alpha_identical_to_r38': True, 'canvas': [W, H],
    'sources': {str(p.relative_to(R)): sha(p) for p in [shape_recipe, hoplite_recipe, OLD/'outline.json', OLD/'artwork/flower_border.png']},
    'artwork': {p.name: sha(p) for p in ART.iterdir()}
}, indent=2))
print('R39 white vector paint prepared; alpha identical to R38')
