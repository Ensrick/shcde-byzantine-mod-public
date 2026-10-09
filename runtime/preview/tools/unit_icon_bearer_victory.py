"""Read-only export of the author-approved R11 cheer, including cloth recovery.

Private 136-phase x eight-facing bank at 30 fps; no native Healer slots.
Uses the same camera, team materials, freezing, shadow and print treatment as
the installed attacks. Never saves or changes the approved scene/cache.
"""
import hashlib
import json
from pathlib import Path
import unit_icon_bearer_attacks as attacks
import unit_icon_bearer_final as base

bpy = base.bpy
UNIT, FILE, MAX_SLOT = 'IconBearerVictory', 'body_bedouin_healer', 1087
BLOCKS = ['victory']
STEM = 'icon_bearer_victory_r11'
SHA = 'f0713e4e77c94c485644f65ebf6ce98bcd6c45297eaaaa86796813246970c067'
BLEND = base.ROOT / STEM / (STEM + '_LOCAL.blend')
INPUTS = ('art/icon_bearer/final_scenes/' + STEM + '/' + BLEND.name,
          'runtime/preview/tools/unit_icon_bearer_final.py',
          'runtime/preview/tools/unit_icon_bearer_attacks.py',
          'runtime/preview/tools/unit_icon_bearer_victory.py',
          'art/icon_bearer/review/victory_r8/CURRENT.json')
INPUTS += ('runtime/preview/tools/icon_bearer_spathion.py',
           'art/icon_bearer/review/spathion_install_r1/approved_r3_prop_meshes.blend',
           'art/icon_bearer/review/spathion_install_r1/asset.json',
           'art/icon_bearer/review/spathion_fit_r1/APPROVAL.json')
SHADOW_EXCLUDE = attacks.SHADOW_EXCLUDE + (
    'IbVictoryR11_IB_Banner', 'IbVictoryR11_IB_Standard_Side_Cloth',
    'IbVictoryR11_Pendant', 'IbVictoryR11_Conforming')

def frames(block):
    assert block == 'victory'
    return [(p, f, False, p * 8 + f) for p in range(136) for f in range(8)]

class Posing(attacks.Posing):
    def __init__(self):
        import anim_cookbook as ac
        import icon_bearer_spathion
        self.gear_receipt = icon_bearer_spathion.apply()
        current = json.loads((base.REPO / 'art/icon_bearer/review/victory_r8/CURRENT.json').read_text())
        assert current['export_authorized'] and current['candidate_sha256'] == SHA
        assert hashlib.sha256(BLEND.read_bytes()).hexdigest() == SHA
        self.rep = json.loads((BLEND.parent / 'receipt.json').read_text())
        assert self.rep['candidate_sha256'] == SHA
        self.sc = bpy.context.scene
        self.tt = bpy.data.objects['Shared_Humanoid_Height']
        ac.play(bpy.data.objects['Shared_Humanoid_CC0_Rig'], bpy.data.actions[self.rep['action']])
        names = {r['object'] for r in self.rep['native_cloths']}
        for o in bpy.data.objects:
            if o.get('collision_source'):
                o.hide_viewport = True
            for m in o.modifiers:
                if m.type == 'CLOTH':
                    m.show_viewport = o.name in names
                    m.show_render = m.show_viewport
            if o.hide_render and any(m.type == 'CLOTH' for m in o.modifiers):
                o.hide_viewport = True
        self.neutral_team()
        self.gpu()
        self.snaps, self.hidden, self.muted, self.key, self.print_cache = [], {}, [], None, {}
    def time(self, block, phase, alt):
        return 85 + phase
    def describe(self, block, phase, alt):
        return f'{STEM} approved cheer frame {85 + phase}, including native cloth recovery'
