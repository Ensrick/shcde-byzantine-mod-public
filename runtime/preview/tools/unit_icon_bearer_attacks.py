"""Read-only export of the two approved Icon Bearer attacks into private banks.

Only slots0..1023 of the new add-on atlas; the installed Healer atlas is untouched.
Uses the existing final-scene renderer, team material settings, turntable freezing
and eagle-mask trimming. No pose, grip, geometry, animation or physics edits.
"""
import os, math, hashlib, json
from pathlib import Path
os.environ['ICON_BEARER_SCENE'] = 'idle'
import unit_icon_bearer_final as base
from icon_bearer_cut_timing import load_profile, native_frame, runtime_seconds
try:
    import bpy
except ImportError:
    bpy = None
UNIT, FILE, MAX_SLOT = 'IconBearerAttacks', 'body_bedouin_healer', 1023
CUT_PLAYBACK = load_profile()
SCENES = {
    'thrust': ('icon_bearer_thrust_r94', '8cfbf0e32351778d72e4ae1a85a76e1b3f7ec502fbba7d2f924d071d66bda560',85,157),
    'cut': (CUT_PLAYBACK['scene_stem'], CUT_PLAYBACK['scene_sha256'],325,919),
}
SCENE = os.environ.get('ICON_BEARER_ATTACK', 'thrust')
STEM, SHA, FIRST, LAST = SCENES[SCENE]
BLEND = base.ROOT/STEM/(STEM+'_LOCAL.blend')
BLOCKS = ['thrust','cut']
INPUTS = tuple(str(base.ROOT/s/(s+'_LOCAL.blend')).replace(str(base.REPO)+os.sep,'').replace('\\','/') for s,h,a,b in SCENES.values()) + ('runtime/preview/tools/unit_icon_bearer_final.py','runtime/preview/tools/unit_icon_bearer_attacks.py')
INPUTS += ('runtime/preview/tools/icon_bearer_cut_timing.py', 'art/icon_bearer/cut_playback.json', CUT_PLAYBACK['review'])
INPUTS += ('runtime/preview/tools/icon_bearer_spathion.py',
           'art/icon_bearer/review/spathion_install_r1/approved_r3_prop_meshes.blend',
           'art/icon_bearer/review/spathion_install_r1/asset.json',
           'art/icon_bearer/review/spathion_fit_r1/APPROVAL.json')
SHADOW_EXCLUDE = base.SHADOW_EXCLUDE + ('IB_R84_Native_IB_Banner','IB_R84_Native_IB_Standard_Side_Cloth','IB_R84_Pendant','IB_R84_Conforming','IB_R94_Thrust_IB_Banner','IB_R94_Thrust_IB_Standard_Side_Cloth','IB_R94_Thrust_Pendant','IB_R94_Thrust_Conforming')
SHADOW_EXCLUDE += ('IB_Cut_Response_R15_Banner_', 'IB_Cut_Response_R15_Pendant_', 'IB_Cut_Response_R15_Conforming_')
def frames(block):
    if block != SCENE: raise SystemExit('One read-only scene per render process; set ICON_BEARER_ATTACK')
    first = 0 if block == 'thrust' else 512
    return [(p,f,False,first+p*8+f) for p in range(64) for f in range(8)]
class Posing(base.Posing):
    def __init__(self):
        import anim_cookbook as ac
        import icon_bearer_spathion
        self.gear_receipt = icon_bearer_spathion.apply()
        assert hashlib.sha256(BLEND.read_bytes()).hexdigest()==SHA, 'Approved scene changed'
        self.rep=json.loads((BLEND.parent/'receipt.json').read_text())
        assert self.rep['candidate_sha256']==SHA
        self.sc=bpy.context.scene;self.tt=bpy.data.objects['Shared_Humanoid_Height']
        ac.play(bpy.data.objects['Shared_Humanoid_CC0_Rig'],bpy.data.actions[self.rep['action']])
        names={r['object'] for r in self.rep['native_cloths']}
        for o in bpy.data.objects:
            if o.get('collision_source'):o.hide_viewport=True
            for m in o.modifiers:
                if m.type=='CLOTH':m.show_viewport=o.name in names;m.show_render=m.show_viewport
            if o.hide_render and any(m.type=='CLOTH' for m in o.modifiers):o.hide_viewport=True
        self.neutral_team();self.gpu()
        self.snaps,self.hidden,self.muted,self.key,self.print_cache=[],{},[],None,{}
    def time(self, block, phase, alt):
        if block == 'cut':
            return native_frame(phase, CUT_PLAYBACK)
        return FIRST+phase*(LAST-FIRST)/63
    def describe(self, block, phase, alt):
        timing = (f', R19 rate0.8, runtime {runtime_seconds(phase,CUT_PLAYBACK):.6f}s, '
                  f'active duration {CUT_PLAYBACK["active_seconds"]:.6f}s' if block == 'cut' else '')
        return f'{STEM} approved frame {self.time(block,phase,alt):.4f}{timing}'
