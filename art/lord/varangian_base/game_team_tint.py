"""Show team-coloured parts in previews as the game does for one player (Claude, 2026-10-06).

The author saw the Varangian cloak cloth's own colour in previews ("The cloak is a light Salmon")
and asked for the game's RGB. In game a team part is a neutral grey multiplied by the player colour
(spriteLoader.defaultColours). team_preview.py matched the grey to the stock Crusader Lord's team
parts: linear 0.84. This gives every material flagged team_colour or lord_team_colour a flat
material of that grey times the player colour (sRGB colour converted to linear; the product then
renders close to the game's sRGB multiply).

Use from a Blender script: import game_team_tint; game_team_tint.apply(player=1)   # 1 = red
"""
import bpy

TEAM_GREY = .84
PALETTE = {1: (0.800, 0.109, 0.219), 2: (0.058, 0.572, 0.831), 3: (0.945, 0.478, 0.121), 4: (1.000, 0.823, 0.137),
           5: (0.654, 0.156, 0.764), 6: (0.435, 0.435, 0.435), 7: (0.274, 0.992, 0.984), 8: (0.301, 0.831, 0.129)}

def _linear(c):
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4

def apply(player=1):
    m = bpy.data.materials.new(f'Game team colour {player}'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*(TEAM_GREY * _linear(c) for c in PALETTE[player]), 1)
    b.inputs['Roughness'].default_value = .85
    n = 0
    for ob in bpy.data.objects:
        if ob.type != 'MESH': continue
        for s in ob.material_slots:
            if s.material and (s.material.get('team_colour') or s.material.get('lord_team_colour')):
                s.link = 'OBJECT'; s.material = m; n += 1
    return n
