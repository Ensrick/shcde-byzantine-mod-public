"""Reuse the approved frozen-scene R122 renderer with a separate R123 plan.

This changes sampling/outputs only. Original scenes, meshes, hands, materials,
camera, lighting and render collection logic are not edited or saved.
"""
from pathlib import Path

source=Path(__file__).resolve().parents[1]/'game_ready_r122/render.py'
code=source.read_text(encoding='utf-8')
old="ap=argparse.ArgumentParser();ap.add_argument('--group',required=True);ap.add_argument('--smoke',action='store_true')"
new=old+";ap.add_argument('--plan',required=True)"
assert code.count(old)==1
code=code.replace(old,new)
old="plan=json.loads((Path(__file__).parent/'plan.json').read_text())"
assert code.count(old)==1
code=code.replace(old,"plan=json.loads(Path(args.plan).read_text())")
old="bpy.ops.wm.open_mainfile(filepath=str(source))"
assert code.count(old)==1
code=code.replace(old,old+"\n    if group['name'].endswith('_sword'):\n        # R37/R90/R92 contain dormant equipped-kit objects. Export the actual\n        # no-javelin kit instead of carrying their spare poles into sword states.\n        for obj in bpy.context.scene.objects:\n            if obj.name.startswith('Vanguard_Javelin'):obj.hide_render=True")
code=code.replace('R122','R123')
exec(compile(code,str(source),'exec'),globals())
