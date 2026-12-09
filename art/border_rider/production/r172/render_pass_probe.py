"""Matched native render-pass comparison on one frozen Border Rider pose."""

import json
from hashlib import sha256
from pathlib import Path
import sys
from time import perf_counter


HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'r164'
ARMS = ('baseline', 'combined_id', 'aov', 'bookend')


def source_setup():
    # Run the exact frozen setup through the material construction only. The
    # render loop below handles matched passes and owns its diagnostic outputs.
    path = BASE / 'render.py'
    old = path.read_text(encoding='utf8')
    end = old.index("benchmark='benchmark' in args")
    return compile(old[:end], str(path), 'exec'), sha256(path.read_bytes()).hexdigest()


class Passes:
    def __init__(self, scope, output):
        self.s = scope
        self.output = output
        self.bpy = scope['bpy']
        self.scene = scope['sc']
        self.layer = self.bpy.context.view_layer
        self.original_compositing = self.scene.render.use_compositing
        self.writers = {}
        self.exr = None

    @staticmethod
    def selector(material, tree):
        if material.get('team_colour_mask_node'):
            return tree.nodes[material['team_colour_mask_node']].outputs[int(material.get('team_colour_mask_socket', 0))]
        if material.get('team_mask_output'):
            return tree.nodes[material['team_mask_output'].split(':')[0]].outputs[0]
        return None

    @staticmethod
    def team(material):
        return float(bool(material.get('team_colour') or material.get('team_color_region')))

    def bind_field(self, tree, material, destination):
        source = self.selector(material, tree)
        if source is None:
            destination.default_value = self.team(material)
        else:
            if source.type in ('RGBA', 'VECTOR'):
                split = tree.nodes.new('ShaderNodeSeparateColor')
                split.mode = 'RGB'
                tree.links.new(source, split.inputs[0])
                source = split.outputs[0]
            if source.type != 'VALUE':
                raise ValueError(f'Unrecognized team field type {source.type}: {material.name}')
            tree.links.new(source, destination)

    def colored_ids(self):
        s = self.s
        for material in s['materials']:
            for upper in (False, True):
                shader = s['mask_copy'](material)
                tree = shader.node_tree
                emission = next(node for node in tree.nodes if node.type == 'OUTPUT_MATERIAL' and node.is_active_output).inputs['Surface'].links[0].from_node
                rgb = tree.nodes.new('ShaderNodeCombineColor')
                rgb.mode = 'RGB'
                self.bind_field(tree, material, rgb.inputs[0])
                rgb.inputs[1].default_value = float(upper)
                rgb.inputs[2].default_value = float(not upper)
                tree.links.new(rgb.outputs[0], emission.inputs['Color'])
                self.writers[(material, upper)] = shader
                if not upper:
                    self.writers[(material, 'hold')] = s['hold_copy'](shader)

    def set_colored_ids(self, layer):
        s = self.s
        for obj, materials in s['original_slots'].items():
            upper = obj in s['upper']
            for index, material in enumerate(materials):
                if material is not None:
                    key = 'hold' if not upper and layer == 'upper' else upper
                    obj.material_slots[index].material = self.writers[(material, key)]

    def setup_aov(self):
        s = self.s
        self.writers.clear()
        for material in s['materials']:
            for upper in (False, True):
                shader = material.copy()
                tree = shader.node_tree
                field = tree.nodes.new('ShaderNodeOutputAOV')
                field.aov_name = 'BR_Fields'
                rgb = tree.nodes.new('ShaderNodeCombineColor')
                rgb.mode = 'RGB'
                self.bind_field(tree, material, rgb.inputs[0])
                rgb.inputs[1].default_value = float(upper)
                rgb.inputs[2].default_value = float(not upper)
                tree.links.new(rgb.outputs[0], field.inputs['Color'])
                self.writers[(material, upper)] = shader
                if not upper:
                    # Keep the original camera holdout, with no custom value
                    # writer able to label a hidden patch of horse as rider.
                    self.writers[(material, 'hold')] = s['holdmat'][material]
        aov = self.layer.aovs.add()
        aov.name = 'BR_Fields'
        aov.type = 'COLOR'
        self.scene.use_nodes = True
        self.scene.render.use_compositing = True
        self.scene.render.compositor_device = 'CPU'
        self.layer.update_render_passes()
        tree = self.scene.node_tree
        tree.nodes.clear()
        render = tree.nodes.new('CompositorNodeRLayers')
        render.layer = self.layer.name
        composite = tree.nodes.new('CompositorNodeComposite')
        tree.links.new(render.outputs['Image'], composite.inputs['Image'])
        fields = tree.nodes.new('CompositorNodeOutputFile')
        fields.base_path = str(self.output)
        fields.format.file_format = 'OPEN_EXR'
        fields.format.color_mode = 'RGBA'
        fields.format.color_depth = '32'
        fields.format.exr_codec = 'ZIP'
        fields.file_slots[0].path = '_field_'
        tree.links.new(render.outputs[aov.name], fields.inputs[0])

    def capture_aov(self, beauty, dest):
        np = self.s['np']
        fields = list(self.output.glob('_field_*.exr'))
        if len(fields) != 1:
            raise ValueError('Expected exactly one native field image')

        def pixels(path):
            image = self.bpy.data.images.load(str(path), check_existing=False)
            try:
                width, height = image.size
                values = np.empty(width * height * 4, np.float32)
                image.pixels.foreach_get(values)
                return values.reshape(height, width, 4)[::-1].copy()
            finally:
                self.bpy.data.images.remove(image)

        alpha = pixels(beauty)[:, :, 3]
        native = pixels(fields[0])[:, :, :3]
        if not np.isfinite(native).all() or not np.any(alpha > 0):
            raise ValueError('Invalid same-render field')
        with dest.open('xb') as stream:
            np.savez_compressed(stream, raw=native, alpha=alpha)
        fields[0].unlink()

    def render(self, arm, pass_name, phase, f):
        s = self.s
        layer = pass_name.split('_')[0]
        s['root'].rotation_euler.z = s['math'].radians((3-f) * 45)
        self.bpy.context.view_layer.update()
        base = f'{arm}_{phase:03d}_{f}_{pass_name}'
        dest = self.output / (base + '.png')
        started = perf_counter()
        s['gk'].render_png(s['cam'].cam, dest, (384, 384))
        finished = perf_counter()
        s['lv'].verify_after_render(s['active'], s['upper'], layer, s['original_camera'])
        field = None
        if arm == 'aov':
            field = self.output / (base + '.npz')
            self.capture_aov(dest, field)
        row = dict(arm=arm, phase=phase, facing=f, pass_name=pass_name, png=dest.name,
                   sha256=sha256(dest.read_bytes()).hexdigest(), render_seconds=finished-started,
                   total_seconds=perf_counter()-started)
        if field:
            row.update(fields=field.name, fields_sha256=sha256(field.read_bytes()).hexdigest())
        print(json.dumps(row), flush=True)
        return row

    def prepare_pass(self, arm, name, phase):
        s = self.s
        layer = name.split('_')[0]
        ids = name.endswith('_id')
        if arm in ('combined_id', 'aov'):
            self.set_colored_ids(layer)
        else:
            s['slots'](ids, layer == 'upper')
        s['rs'].set_view(self.scene, 'Raw' if ids else s['cfg']['render']['view_transform'])
        self.scene.cycles.samples = 1 if ids else 64
        time = s['row']['source_phases'][phase]
        self.scene.frame_set(s['math'].floor(time), subframe=time % 1)
        s['root'].rotation_euler.z = 0
        self.bpy.context.view_layer.update()
        s['lv'].set_layer(s['active'], s['upper'], layer, s['original_camera'])


def main():
    setup, source_hash = source_setup()
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    if args == ['--validate']:
        print('PASS frozen setup compiles')
        return
    if len(args) != 1:
        raise ValueError('Expected a fresh owned diagnostic output')
    destination = Path(args[0]).resolve()
    if not destination.is_relative_to((HERE / '_work').resolve()) or destination.name != 'pixels':
        raise ValueError('Unexpected diagnostic output root')
    destination.mkdir(exist_ok=False)
    started = perf_counter()
    sys.argv = ['blender', '--', 'moving_aim_0', 'smoke']
    scope = {'__file__': str(BASE / 'render.py')}
    exec(setup, scope)
    runner = Passes(scope, destination)
    setup_seconds = perf_counter() - started
    rows = []
    timings = {}
    arms = dict(baseline=('lower_beauty', 'upper_beauty', 'lower_id', 'upper_id'),
                combined_id=('lower_id', 'upper_id'), aov=('lower_beauty', 'upper_beauty'),
                bookend=('lower_beauty', 'upper_beauty'))
    for arm in ARMS:
        begun = perf_counter()
        if arm == 'combined_id':
            runner.colored_ids()
        if arm == 'aov':
            runner.setup_aov()
        if arm == 'bookend':
            runner.scene.render.use_compositing = runner.original_compositing
        for name in arms[arm]:
            runner.prepare_pass(arm, name, 0)
            for facing in range(8):
                rows.append(runner.render(arm, name, 0, facing))
        timings[arm] = perf_counter()-begun
        print(f'PASS_BLOCK {arm} {timings[arm]:.3f}', flush=True)
    assert scope['sha'](scope['path']) == scope['row']['candidate_sha256']
    data = dict(schema='border-rider-r172-render-pass-probe/1', source_exporter_sha256=source_hash,
                scene_sha256=scope['row']['candidate_sha256'], action='moving_aim_0', canvas=[384, 384],
                setup_seconds=setup_seconds, arm_wall_seconds=timings, rows=rows, complete_action=False, installed=False)
    (destination/'PROBE.json').write_text(json.dumps(data, indent=2)+'\n', encoding='utf8')


if __name__ == '__main__':
    main()
