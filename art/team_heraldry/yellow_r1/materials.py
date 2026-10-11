"""Reversible, semantic 3D artwork edits for the shared yellow-team rule.

Use AFTER the unit's appearance/brightness adapter. No scene, image, geometry,
UV, animation, mask or stock material is rewritten. Call restore() before
changing pattern or exporting a normal bank. Never infer artwork from skin or
armor pixel colors. Yellow is an export appearance, not a Blender team tint.
"""
import hashlib
import json
from pathlib import Path

POLICY = json.loads((Path(__file__).parent/'policy.json').read_text())
WHITE = tuple(POLICY['yellow_artwork_linear_rgba'])


def material_digest(mat):
    def value(socket):
        v = getattr(socket, 'default_value', None)
        try:
            return tuple(v)
        except TypeError:
            return v
    return hashlib.sha256(repr((
        [(n.name, n.bl_idname, [(s.identifier, value(s)) for s in n.inputs],
          [(s.identifier, value(s)) for s in n.outputs],
          getattr(getattr(n, 'image', None), 'name', None)) for n in mat.node_tree.nodes],
        sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier)
               for l in mat.node_tree.links))).encode()).hexdigest()


class Patch:
    """One material's edit, with exact link/value restoration verified."""
    def __init__(self, mat):
        self.mat = mat
        self.nt = mat.node_tree
        self.before = material_digest(mat)
        self.sockets = []
        self.nodes = []

    def set(self, socket, value):
        self.sockets.append((socket, tuple(socket.default_value),
                             [l.from_socket for l in socket.links] if not socket.is_output else None))
        if not socket.is_output:
            for link in list(socket.links):
                self.nt.links.remove(link)
        socket.default_value = value

    def new(self, kind, suffix):
        n = self.nt.nodes.new(kind)
        n.name = 'Byzantine_Yellow_Artwork_'+suffix
        self.nodes.append(n)
        return n

    def white_gold_only(self, socket):
        """Only the already isolated compass artwork: preserve blue facets.

        This is the original Hoplite gold-selection key, applied within the
        Sentinel's existing artwork socket. It never samples the team field.
        """
        assert len(socket.links) == 1
        color = socket.links[0].from_socket
        self.set(socket, WHITE)
        split = self.new('ShaderNodeSeparateColor','CompassChannels')
        split.mode = 'RGB'
        self.nt.links.new(color,split.inputs[0])
        diff = self.new('ShaderNodeMath','CompassGoldKey')
        diff.operation = 'SUBTRACT'
        self.nt.links.new(split.outputs['Green'],diff.inputs[0])
        self.nt.links.new(split.outputs['Blue'],diff.inputs[1])
        key = self.new('ShaderNodeMapRange','CompassGoldCoverage')
        key.clamp = True
        key.inputs['From Min'].default_value = .03
        key.inputs['From Max'].default_value = .15
        self.nt.links.new(diff.outputs[0],key.inputs['Value'])
        mix = self.new('ShaderNodeMixRGB','CompassWhitePaint')
        self.nt.links.new(key.outputs['Result'],mix.inputs[0])
        self.nt.links.new(color,mix.inputs[1])
        mix.inputs[2].default_value = WHITE
        self.nt.links.new(mix.outputs[0],socket)

    def restore(self):
        for socket,value,links in reversed(self.sockets):
            if links is not None:
                for link in list(socket.links):
                    self.nt.links.remove(link)
            socket.default_value = value
            if links is not None:
                for source in links:
                    self.nt.links.new(source,socket)
        for node in reversed(self.nodes):
            self.nt.nodes.remove(node)
        assert material_digest(self.mat) == self.before, self.mat.name
        self.sockets.clear(); self.nodes.clear()

    def receipt(self):
        return {'material':self.mat.name,'before':self.before,
                'after':material_digest(self.mat),'edited_sockets':len(self.sockets),
                'added_nodes':[n.name for n in self.nodes]}


def apply(unit, pattern, materials, *, shape='kite'):
    """Apply to explicitly supplied artwork materials; returns reversible edits.

    White-only patterns are a no-op. Unknown patterns fail instead of making
    equipment white. Call once per source bank after its final paint adapter.
    """
    rule = POLICY['units'][unit]
    if pattern in rule['unchanged_patterns']:
        return []
    assert pattern in rule['gold_patterns'], (unit,pattern)
    changes = []
    for mat in dict.fromkeys(m for m in materials if m and m.use_nodes):
        n = mat.node_tree.nodes
        if unit == 'Hoplite' and 'Hoplite_Pale_Cream_Gold' in n:
            p = Patch(mat); p.set(n['Hoplite_Pale_Cream_Gold'].outputs[0],WHITE)
        elif unit == 'Sentinel' and 'Fixed_pattern_over_team_field' in n:
            p = Patch(mat); socket=n['Fixed_pattern_over_team_field'].inputs[2]
            if pattern == 'scalloped_star':
                p.white_gold_only(socket)
            else:
                p.set(socket,WHITE)
        elif unit == 'Vanguard' and shape == 'kite' and 'R125_PaintGrain' in n:
            p = Patch(mat); p.set(n['R125_PaintGrain'].inputs[2],WHITE)
        elif unit == 'Vanguard' and shape == 'triangular':
            assert not mat.get('team_colour'), 'Supply the paint object, not the team board'
            p = Patch(mat)
            for bs in [node for node in n if node.type == 'BSDF_PRINCIPLED']:
                p.set(bs.inputs['Base Color'],WHITE)
            assert p.sockets, ('No opaque artwork branch',mat.name)
        elif unit == 'IconBearer' and mat.name.split('.')[0] == 'IB_R39_Eagle_Gold_Print':
            p = Patch(mat)
            # The existing luminance curve and transparent paper key are kept.
            tint = n['Vector Math']
            assert tint.operation == 'MULTIPLY'
            p.set(tint.inputs[1],(1.,1.,1.))
        elif unit == 'IconBearer' and mat.name.split('.')[0] == 'IB_Banner_Gold':
            p = Patch(mat); p.set(n['Principled BSDF'].inputs['Base Color'],WHITE)
        else:
            continue
        assert material_digest(mat) != p.before, ('No visible edit',mat.name)
        changes.append(p)
    assert changes, ('Missing semantic artwork material',unit,pattern,shape)
    return changes


def restore(changes):
    for change in reversed(changes):
        change.restore()
