"""Render native-style interaction edges from the author's existing spear shield.

No native pixels are copied. The art remains the same source at the same scale.
Only its perimeter and saturated red residue around transparent edges change.
"""
from pathlib import Path
import argparse, importlib.util
import numpy as np
from PIL import Image, ImageFilter, ImageOps

STATES = ('normal', 'hover', 'active', 'disabled')

def masks(image):
    # Use the complete actual compositing layer, not a brightness threshold.
    # The threshold missed softened tip pixels and recolored them pink-red.
    path = Path(__file__).resolve().parents[1] / 'units/tools/polish_tab_shield.py'
    spec = importlib.util.spec_from_file_location('spear_source', path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    original = Image.open(module.SOURCE).convert('RGBA').resize(module.SIZE, Image.Resampling.LANCZOS)
    layer = module.polished_spear(original, module.spear_pixels(np.asarray(original)))
    alpha = Image.new('L', image.size, 0); alpha.paste(layer.getchannel('A'), (5, 5))
    return np.asarray(alpha) > 0

def render_states(normal):
    normal = normal.convert('RGBA')
    if normal.size != (60, 70): raise ValueError('Expected existing60x70 icon')
    a = np.asarray(normal).copy(); spear = masks(normal)
    # Native artwork uses a continuous dark normal edge and a thicker neutral
    # pale selected bevel, already present in its sprite rather than a radio dot.
    solid = Image.fromarray(np.where(a[:, :, 3] > 64, 255, 0).astype('uint8'))
    # Build the edge inward so neither canvas, silhouette, spear nor tab layout changes.
    padded = ImageOps.expand(solid, border=3, fill=0)
    def edge(size):
        inner = padded.filter(ImageFilter.MinFilter(size)).crop((3, 3, 63, 73))
        return np.asarray(solid) > np.asarray(inner)
    edge1, edge2, edge3 = edge(3), edge(5), edge(7)
    out = {}
    for state in STATES:
        b = a.copy(); rgb = a[:, :, :3].astype(float)
        if state == 'hover':
            rgb[:, :, 0] *= 1.03; rgb[:, :, 1] *= .74; rgb[:, :, 2] *= 1.25
        elif state == 'active':
            rgb[:, :, 0] = rgb[:, :, 0] * 1.30 + 8; rgb[:, :, 1] *= .34; rgb[:, :, 2] *= .50
        elif state == 'disabled':
            grey = (rgb[:, :, 0] * .30 + rgb[:, :, 1] * .59 + rgb[:, :, 2] * .11) * .57
            rgb = np.repeat(grey[:, :, None], 3, axis=2)
        rgb = np.clip(np.rint(rgb), 0, 255).astype('uint8')
        # Preserve the existing spear, with no added selection marker or local patch.
        if state in ('hover', 'active'):
            rgb[spear] = np.clip(np.rint(a[:, :, :3][spear].astype(float) * (1.13 if state == 'hover' else 1.09)), 0, 255).astype('uint8')
        elif state == 'disabled':
            rgb[spear] = np.rint(a[:, :, :3][spear] * .54).astype('uint8')
        if state == 'normal': rgb[edge1 & ~spear] = (38, 29, 20)
        elif state == 'hover':
            rgb[edge2 & ~spear] = (153, 140, 117); rgb[edge1 & ~spear] = (69, 62, 51)
        elif state == 'active':
            rgb[edge3 & ~spear] = (172, 170, 155); rgb[edge2 & ~spear] = (206, 202, 187); rgb[edge1 & ~spear] = (92, 89, 76)
        else: rgb[edge1 & ~spear] = (31, 25, 18)
        b[:, :, :3] = rgb
        # Source reduction left saturated red RGB in nearly transparent pixels.
        # Keep antialias alpha but replace that residue with the local neutral edge.
        fringe = a[:, :, 3] <= 64
        b[fringe] = a[fringe]
        b[:, :, :3][fringe] = (38, 29, 20)
        b[a[:, :, 3] == 0] = (0, 0, 0, 0)
        out[state] = Image.fromarray(b)
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--source', required=True); ap.add_argument('--out', required=True); args = ap.parse_args()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    for state, im in render_states(Image.open(args.source)).items(): im.save(out / ('tab_' + state + '.png'))
    print('Rendered four60x70 states; original alpha/art layout and spear source preserved.')

if __name__ == '__main__': main()
