"""Scoped camera/render clone with each receiver's existing production mask path."""
import ast
from pathlib import Path
H=Path(__file__).resolve().parent;src=(H/'render_motion.py').read_text()
def replace(a,b):
 global src
 assert src.count(a)==1,a;src=src.replace(a,b)
replace("    parser.add_argument('--out',", "    parser.add_argument('--unit',required=True,choices=('vanguard','sentinel'))\n    parser.add_argument('--rig',required=True)\n    parser.add_argument('--out',")
start=src.index('    # Use the approved Chi-Rho');end=src.index('    rs.setup_render(cfg, args.samples)',start)
src=src[:start]+'''    import importlib.util
    def mod(name,path):
        sp=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
    regions=[];unit_mask=None;unit_paint=None
    if args.unit=='sentinel':
        # Match the Sentinel's existing R66 production neutral-field/mask recipe,
        # retaining the approved deeper R65 source albedo and fixed paint.
        for mat in bpy.data.materials:
            if not mat.use_nodes:continue
            for node in mat.node_tree.nodes:
                if node.get('team_preview'):node.inputs[2].default_value=(1,1,1,1)
                if node.name=='SHCDE_Team_Color':node.outputs[0].default_value=(.67,.67,.67,1)
        unit_mask=mod('_r48_sentinel_prod',REPO/'art/sentinel/game_ready_r66/render.py').Mask()
    else:
        unit_paint=mod('_r48_vanguard_prod',REPO/'art/vanguard/appearance_r132/pattern_adapter.py');unit_paint.set_team(None)
''' +src[end:]
replace("    review_shield=bpy.data.objects['Byzantine_Left_Forearm_Shield']", "    shield_name='Vanguard_Kite_Shield' if args.unit=='vanguard' else next(o.name for o in bpy.data.objects if o.name.startswith('Sentinel_Alt_Round_R8_VikingShieldWood_Circle.000') and not o.hide_render)\n    review_shield=bpy.data.objects[shield_name]")
replace('    mask_mat = rs.mask_material()','    mask_mat = None')
replace("    rig = bpy.data.objects.get('Shared_Humanoid_CC0_Rig')",'    rig = bpy.data.objects.get(args.rig)')
replace("            vl.material_override = mask_mat\n            rs.set_view", "            visible=[o for o in scene.objects if o.type=='MESH' and not o.hide_render]\n            if unit_mask:unit_mask.set(True)\n            else:saved_mask=unit_paint.apply_mask(visible)\n            rs.set_view")
replace("            b, m = load(bp), load(mp)", "            if unit_mask:unit_mask.set(False)\n            else:unit_paint.restore_mask(saved_mask)\n            b, m = load(bp), load(mp)")
replace("        'preview_soil':", "        'receiving_unit':args.unit,'actual_deforming_rig':args.rig,\n        'receiver_mask_recipe':'Sentinel R66 per-material mask / Vanguard R132 safe material-slot mask; approved current albedo retained',\n        'preview_soil':")
ast.parse(src);(H/'render_receivers.py').write_text(src,encoding='utf-8');print('RECEIVER_PRODUCTION_RENDERER_READY')
