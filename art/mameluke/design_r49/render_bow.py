"""R49: the Mameluke performing the Border Rider's approved forward bow shot, stationary (R88) and riding (R80).

Author, 2026-10-05: "The border rider bow animations are finished. Can we use those?" then "let's see the bow
animations". Both units share the Shared_Humanoid_CC0_Rig (65 common bones, identical lengths, same seat) and the
Kenchoo horse rig, so the approved motion is used unchanged: this script runs the Border Rider pipeline
(riding_shot_r80 upper/lower/combine/apply, R88's synchronized native idle 16 for the standing horse) and swaps the
visible body and gear for the Mameluke's R42 gold-trim assembly.

- Mameluke objects are appended from the R42 scene and re-pointed to this scene's rig, horse and turntables.
- His two deforming arm helpers fold into Border Rider bones: MAM_R19_ARM_L_Twist -> lowerarm_l,
  CAT_R1_ARM_R_Twist -> ANAT_R44_R_Forearm_Twist when that bone deforms, else lowerarm_r.
- Hidden: Border Rider outfit/arms/buckle, light tack, harness, reins, saddle links, slung spear and Chi-Rho shield.
  Kept from the Border Rider: bow, drawn string, arrows and quiver (the arrow draw reaches that quiver).
- Not shown: his grip-held shield (blocks the draw from the bow hand) and reins (dropped while shooting, as R80).
- The Mameluke's lance is not shown: where it goes while shooting is the author's open decision. His own bow
  and quiver stay out; the bow case is shown empty.
No source file is written; frames go to D:. Review only.
Run (Border Rider reference scene must be open):
  pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend
       -Script <this file> -Tag claude_mameluke_r49_bow   (from the shcde-byzantine-mod root)
"""
import sys, json, hashlib
from pathlib import Path
sys.dont_write_bytecode = True
SM = Path(r'C:\Users\danjo\source\repos\shcde-byzantine-mod\art\border_rider\candidates\shared_mount')
sys.path.insert(0, str(SM))
import bpy
import numpy as np
from mathutils import Vector
import render_stationary_bank_r88 as r88

forward, base = r88.forward, r88.base
MAM = Path(r'D:\CodexArt\shcde-mameluke-design\design_r42\Mameluke_Ruddy_gold_Lance_Clear_Sheathed_Hilt_R42.blend')
MAM_SHA = '3b1bed2fff23489a4a84f8f170de594da59de4ed63fa76466a1e2cf4160a5dcc'
OUT = Path('D:/CodexArt/shcde-mameluke-design/design_r49/frames')
ARGS = dict(a.split('=', 1) for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []))
MODES = ARGS.get('modes', 'stationary,riding').split('+')
STEP = int(ARGS.get('step', '1'))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(MAM) == MAM_SHA

RIDER = ['Byzantine_Mail_Front_Slit_Liner', 'CC0_Eyebrows', 'CC0_Eyes', 'CC0_Head_Only',
         'Cataphract_Varangian_Bracers_Greaves_Boots_R2', 'Cataphract_Varangian_Gloved_Hands_R2',
         'Mameluke_CC0_Black_Beard_R11', 'Mameluke_Dark_Metal_Lamellar_R8', 'Mameluke_Fitted_Tapered_Sash_R4',
         'Mameluke_Folded_Helmet_Rim_Wrap_R24', 'Mameluke_Lower_Helmet_R14',
         'Mameluke_Original_Round_VikingShieldHandle_R16', 'Mameluke_Seljuk_Eagle_Shield_R28',
         'Mameluke_R38_Bow_Case_Rolled_Lip', 'Mameluke_R38_Curved_Leather_Bow_Case',
         'Mameluke_R38_Kit_Suspension_1', 'Mameluke_R38_Kit_Suspension_2', 'Mameluke_R38_Kit_Suspension_3',
         'Mameluke_R38_Matching_Sabre_Scabbard', 'Mameluke_R38_Scabbard_Suspension_Ring_1',
         'Mameluke_R38_Scabbard_Suspension_Ring_2', 'Mameluke_Sabre_Roll_Corrected_R10']
HORSE = ['Cataphract_R10_Eye_Blinder_L', 'Cataphract_R10_Eye_Blinder_R', 'Cataphract_R10_Hind_Leather_Hem',
         'Cataphract_R10_Leather_Reins', 'Cataphract_R10_Team_Leather_Bridle',
         'Cataphract_R12_Leather_Tail_Parting_Edges', 'Cataphract_R13_Arched_Tail_Opening_Leather',
         'Cataphract_R13_Upper_Tail_Lamellar_Closure', 'Cataphract_R15_Open_Front_Seam_Leather',
         'Cataphract_R15_Split_Front_Leather_Hem', 'Cataphract_R6_Curved_Cantle', 'Cataphract_R6_Curved_Leather_Flap_L',
         'Cataphract_R6_Curved_Leather_Flap_R', 'Cataphract_R6_Curved_Pommel', 'Cataphract_R6_Curved_Saddle_Seat',
         'Cataphract_R6_Front_Quarter_Armor', 'Cataphract_R6_Original_Straps_Stirrups',
         'Cataphract_R6_Team_Saddle_Blanket', 'Cataphract_R7_Hind_Quarter_Armor',
         'Cataphract_R8_Fitted_Throat_Neck_Armor', 'Cataphract_R9_Joined_Poll_Face_Armor']
BR_HIDE = ['Male_Peasant_Arms', 'Shared_Humanoid_Rectangular_Buckle', 'Warrior_Part_Upper', 'Warrior_Part_Skirt_L',
           'Warrior_Part_Skirt_R', 'Warrior_Part_Leg_L', 'Warrior_Part_Leg_R', 'BR_Spear', 'BR_Spear_Strap', 'BR_Tack',
           'BR_R30_Fitted_Harness', 'BR_R30_Reins', 'BR_R31_Rear_Saddle_Connections',
           'Sentinel_Alt_Round_R8_VikingShieldHandle_Circle.003', 'Sentinel_Alt_Round_R8_VikingShieldWood_Circle.000',
           'Sentinel_Alt_Round_R8_VikingShielRIm_Circle.009']

s = forward.setup()
rig, horse = bpy.data.objects['Shared_Humanoid_CC0_Rig'], bpy.data.objects['AnimalArmature']
targets = {'Horse_Turntable': bpy.data.objects['Horse_Turntable'], 'Review_Turntable': bpy.data.objects['Review_Turntable'],
           'Shared_Humanoid_Height': bpy.data.objects['Shared_Humanoid_Height']}
before = set(bpy.data.objects)
with bpy.data.libraries.load(str(MAM), link=False) as (src, dst):
    dst.objects = [n for n in RIDER + HORSE if n in src.objects]
loaded = list(dst.objects); assert len(loaded) == len(RIDER) + len(HORSE), len(loaded)
mam_rig = next(o for o in set(bpy.data.objects) - before if o.type == 'ARMATURE' and 'MAM_R19_ARM_L_Twist' in o.data.bones)
# Rest check: the Mameluke's rest rig against this scene's rig, bone by bone.
common = [b.name for b in mam_rig.data.bones if b.name in rig.data.bones]
rest_err = max(float(np.abs(np.array(mam_rig.data.bones[n].matrix_local) - np.array(rig.data.bones[n].matrix_local)).max()) for n in common)
print('## rest check', len(common), 'common bones, max matrix_local difference', rest_err, flush=True)


def retarget(o):
    p = o.parent
    if p is not None and p not in loaded:
        if p.type == 'ARMATURE' and 'MAM_R19_ARM_L_Twist' in p.data.bones: o.parent = rig
        elif p.type == 'ARMATURE': o.parent = horse
        else:
            key = next((k for k in targets if p.name.startswith(k)), None); assert key, (o.name, p.name); o.parent = targets[key]
    for m in o.modifiers:
        if m.type == 'ARMATURE' and m.object is not None:
            m.object = rig if 'MAM_R19_ARM_L_Twist' in m.object.data.bones else horse
        elif getattr(m, 'object', None) is not None and m.object not in loaded:
            print('## WARNING modifier object', o.name, m.name, m.type, m.object.name, flush=True)


right_twist = 'ANAT_R44_R_Forearm_Twist' if rig.data.bones.get('ANAT_R44_R_Forearm_Twist') and rig.data.bones['ANAT_R44_R_Forearm_Twist'].use_deform else 'lowerarm_r'
FOLD = {'MAM_R19_ARM_L_Twist': 'lowerarm_l', 'CAT_R1_ARM_R_Twist': right_twist}
for o in loaded:
    bpy.context.scene.collection.objects.link(o)
    retarget(o)
    if o.type == 'MESH':
        for src_name, dst_name in FOLD.items():
            g = o.vertex_groups.get(src_name)
            if g is None: continue
            t = o.vertex_groups.get(dst_name) or o.vertex_groups.new(name=dst_name)
            for v in o.data.vertices:
                for e in v.groups:
                    if e.group == g.index and e.weight > 0: t.add([v.index], e.weight, 'ADD')
            o.vertex_groups.remove(g)
print('## folded twist helpers ->', FOLD, flush=True)


# Preview-only: his grip-held round shield sits in the bow hand and blocks the draw (the Border Rider's is
# strapped to the forearm); its shooting position is the author's call. Reins drop while shooting, as R80's do.
MAM_HIDE = {'Mameluke_Seljuk_Eagle_Shield_R28', 'Mameluke_Original_Round_VikingShieldHandle_R16', 'Cataphract_R10_Leather_Reins'}


def enforce():
    for n in BR_HIDE:
        ob = bpy.data.objects.get(n)
        if ob: ob.hide_render = True
    for o in loaded: o.hide_render = o.name in MAM_HIDE


native_idle = s['idle'][16]
stand = forward.r28.synchronize_seat(s['stage'], {**native_idle, 'pose': native_idle['pose'].clone(), 'reins': []})
base.rs.setup_render(base.CFG, 8); base.rs.setup_lights(base.CFG, base.CFG['lighting']['preset'])
prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
for dev in prefs.devices: dev.use = dev.type == 'OPTIX'
bpy.context.scene.cycles.device = 'GPU'
cam = base.hc.gk.ensure_camera('Mameluke_R49_Bow')
VIEWS = {'game': (0, .866, -.5), 'side': (-1, 0, -.12)}
receipt = {'mameluke_scene': str(MAM), 'mameluke_sha256': MAM_SHA, 'rest_matrix_error': rest_err, 'fold': FOLD,
           'fps': forward.FPS, 'count': forward.COUNT, 'frames': {}}
for mode in MODES:
    for i in range(0, forward.COUNT, STEP):
        t = i / forward.FPS
        up = forward.upper(s, t)
        low = stand if mode == 'stationary' else forward.lower(s, t, 0)
        f, _ = forward.combine(s, up, low)
        forward.apply(s, f); enforce(); bpy.context.view_layer.update()
        for view, d in VIEWS.items():
            path = OUT / mode / view / f'{i + 1:03d}.png'; path.parent.mkdir(parents=True, exist_ok=True)
            base.hc.gk.aim_camera(cam, Vector((0, 0, 1.55)), Vector(d), 4.25)
            base.hc.gk.render_png(cam, path, (512, 512))
            receipt['frames'][f'{mode}/{view}/{i + 1:03d}'] = sha(path)
        if i % 12 == 0: print('## rendered', mode, i + 1, flush=True)
assert sha(MAM) == MAM_SHA
Path(OUT.parent / 'render_receipt.json').write_text(json.dumps(receipt, indent=2))
print('## done', OUT, flush=True)
