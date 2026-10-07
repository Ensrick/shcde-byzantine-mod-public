"""R66 Archer carrier mapping. Slots are zero based, facings native 0..7.

Export every approved action independently. Dig/fill is an explicit visible
stationary placeholder; carrier holes reuse approved frames, never new motion.
"""
STRIDE = 2048
PATTERNS = 7
RELAXED = 1752
DRAW_UP = 1768
DRAW_DOWN = 1832
MAX_LOCAL = 1895
MAX_SLOT = (PATTERNS - 1) * STRIDE + MAX_LOCAL

def frames(block):
    if block in ('walk', 'sprint'):
        start = 0 if block == 'walk' else 128
        for p in range(16):
            for alt in (False, True):
                for f in range(8): yield p, f, alt, start + p * 8 + f
    elif block.startswith('draw_'):
        start = {'draw_level':256, 'draw_up':DRAW_UP, 'draw_down':DRAW_DOWN}[block]
        for p in range(8):
            for f in range(8): yield p, f, False, start+p*8+f
    elif block.startswith('aim_'):
        start,n={'aim_level':(320,1),'aim_up':(448,4),'aim_down':(544,4)}[block]
        for p in range(n):
            for f in range(8):yield p,f,False,start+p*8+f
    elif block.startswith('release_'):
        start={'release_level':384,'release_up':480,'release_down':576}[block]
        for p in range(8):
            for f in range(8):yield p,f,False,start+p*8+f
    elif block=='celebrate':
        for p in range(12):
            for h in range(4):
                slot=643+p*4+h
                yield p,h*2,False,slot-48 if slot>=688 else slot
    elif block in ('alert','relaxed'):
        for p in range(16):yield p,3,False,(688 if block=='alert' else RELAXED)+p
    elif block=='rest':
        for p in range(15):yield p,3,False,704+p
    elif block in ('chop','sweep'):
        # Native primary has six phases; alternate has three. Preserve the
        # complete windup, strike and return instead of truncating the source.
        start,n=(792,6) if block=='chop' else (864,3)
        for p in range(n):
            for f in range(8):yield p,f,False,start+p*8+f
    elif block=='climb':
        for p in range(12):
            for f in range(8):yield p,f,False,888+p*8+f
    elif block=='dig_placeholder':
        for f in range(8):yield 0,f,False,1048+f
    elif block in ('death_arrow','death_melee','death_disease'):
        start={'death_arrow':1176,'death_melee':1368,'death_disease':1560}[block]
        for p in range(24):
            for f in range(8):yield p,f,False,start+p*8+f
    else:raise ValueError(block)

BLOCKS=('walk','sprint','draw_level','aim_level','release_level',
        'draw_up','aim_up','release_up','draw_down','aim_down','release_down',
        'alert','relaxed','rest','chop','sweep','celebrate','climb',
        'dig_placeholder','death_arrow','death_melee','death_disease')

def aliases():
    # Repeated stationary dig phases, unused carrier holes and compatibility
    # fallback for the carrier's historical ladder-fall range.
    for start,end,source in ((328,384,320),(719,792,688),(840,864,792),
                             (984,1048,1368),(1056,1176,1048)):
        for slot in range(start,end):yield slot,source+(slot-start)%8
    # Three slots are not requested by the game's cheer table.
    for slot in (644,645,646):
        pass
