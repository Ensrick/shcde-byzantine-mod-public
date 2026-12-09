"""Read a model-authored team mask from the same Cycles render as the beauty."""
import struct
import zlib

import bpy
import numpy as np


PASS = 'MamelukTeamWeight'


def install(scene, root):
    scene.use_nodes = True
    scene.render.use_compositing = True
    layer = bpy.context.view_layer
    aov = layer.aovs.add()
    aov.name = PASS
    aov.type = 'VALUE'
    layer.update_render_passes()
    tree = scene.node_tree
    tree.nodes.clear()
    render = tree.nodes.new('CompositorNodeRLayers')
    render.layer = layer.name
    output = tree.nodes.new('CompositorNodeComposite')
    tree.links.new(render.outputs['Image'], output.inputs['Image'])
    fields = tree.nodes.new('CompositorNodeOutputFile')
    fields.base_path = str(root)
    fields.format.file_format = 'OPEN_EXR'
    fields.format.color_mode = 'BW'
    fields.format.color_depth = '32'
    fields.format.exr_codec = 'ZIP'
    fields.file_slots[0].path = '_current_team_'
    tree.links.new(render.outputs[PASS], fields.inputs[0])


def instrument(tree, selector, team):
    writer = tree.nodes.new('ShaderNodeOutputAOV')
    writer.aov_name = PASS
    if selector is None:
        writer.inputs['Value'].default_value = float(team)
    else:
        tree.links.new(tree.nodes[selector].outputs[0], writer.inputs['Value'])


def image_pixels(path):
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        w, h = image.size
        pixels = np.empty(w * h * 4, np.float32)
        image.pixels.foreach_get(pixels)
        return pixels.reshape(h, w, 4)[::-1].copy()
    finally:
        bpy.data.images.remove(image)


def write_mask(path, weights, alpha):
    # Cycles averages the scalar over all subsamples, including transparent
    # background. The existing atlas contract expects a straight mask value.
    straight = np.divide(weights, alpha, out=np.zeros_like(weights), where=alpha > 0)
    red = np.rint(np.clip(straight, 0., 1.) * 255).astype(np.uint8)
    h, w = red.shape
    rows = np.zeros((h, 1 + 4 * w), dtype=np.uint8)
    rows[:, 1::4] = red
    rows[:, 4::4] = np.rint(np.clip(alpha, 0., 1.) * 255).astype(np.uint8)

    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data))

    header = struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)
    path.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) +
                     chunk(b'IDAT', zlib.compress(rows.tobytes(), 2)) + chunk(b'IEND', b''))


def capture(root, colour, destination):
    fields = list(root.glob('_current_team_*.exr'))
    if len(fields) != 1:
        raise RuntimeError(f'Expected one team EXR, received {len(fields)}')
    raw = image_pixels(fields[0])[:, :, 0]
    alpha = image_pixels(colour)[:, :, 3]
    if raw.shape != alpha.shape or not np.isfinite(raw).all() or not np.any(alpha > 0):
        raise RuntimeError('Malformed team AOV or beauty alpha')
    write_mask(destination, raw, alpha)
    fields[0].unlink()
