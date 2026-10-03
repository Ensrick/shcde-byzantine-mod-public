"""Frozen first game assembly of the approved Fire Siphoner, with private banks.

Flames are never part of the unit mesh or sprite. The export records the
physical nozzle socket independently in attachments.json for a later VFX route.
"""
import unit_fire_siphoner_final as native

BLEND, UNIT, FILE = native.BLEND, native.UNIT, native.FILE
SHADOW_EXCLUDE = native.SHADOW_EXCLUDE
INPUTS = native.INPUTS + (
    'runtime/preview/tools/unit_fire_siphoner_final.py',
    'art/fire_siphoner/game_r1/render_game_sprites.py',
    'art/hoplite/sprites/sprite_config.json',
    'art/hoplite/sprites/render_sprites.py',
    'art/hoplite/sprites/finish_sprites.py',
)
# label: (first slot, number of phases, seconds, cyclic). Eight facings each.
BANKS = {
    'ready': (1256, 32, 4.0, True),
    'rest': (1512, 40, 5.0, True),
    'inspection': (1832, 48, 6.0, False),
    'run': (2216, 16, 0.8, True),
    'vertical': (2344, 32, 1.4, False),
    'cheer': (2600, 32, 2.8, False),
    'aim_low': (2856, 32, 3.575, False),
    'aim_high': (3112, 32, 3.575, False),
}
MAX_SLOT = 3367
BLOCKS = native.BLOCKS + ['private_' + label for label in BANKS]

def frames(block):
    if not block.startswith('private_'):
        return native.frames(block)
    label = block.removeprefix('private_')
    first, count, _seconds, _cyclic = BANKS[label]
    return [(p, f, False, first + 8*p + f) for p in range(count) for f in range(8)]

class Posing(native.Posing):
    def mapping(self, block, phase, alt):
        if not block.startswith('private_'):
            return super().mapping(block, phase, alt)
        label = block.removeprefix('private_')
        _first, count, _seconds, cyclic = BANKS[label]
        if label in ('aim_low', 'aim_high'):
            suffix = label[3:]
            p = phase + 1
            if p <= 8:
                return 'ready_to_aim' + suffix, 1 + (p-1)*24/7
            if p <= 24:
                return label, 1
            return 'aim_to_ready' + suffix, 1 + (p-25)*24/7
        a, b = self.receipt['pairs'][label]['range']
        # Loops omit the repeated endpoint; gestures retain their final pose.
        return label, a + phase*(b-a)/(count if cyclic else count-1)

    def sample_key(self, block, phase, alt, facing):
        label, t = self.mapping(block, phase, alt)
        return label, round(t, 9), facing
