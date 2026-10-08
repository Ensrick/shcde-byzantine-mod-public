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
code=code.replace('R122','R123')
exec(compile(code,str(source),'exec'),globals())
