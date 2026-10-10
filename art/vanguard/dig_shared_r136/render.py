"""Scoped R48 native review adapter: same lighting/masks, native red in sRGB."""
import hashlib,importlib.util
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
SOURCE=R/'art/hoplite/actions/dig_equipped_shared_r48/render_receivers.py'
PIN='da254bff43cfcc60101c3e971452964abed553c0b65b884a18c2b149e267070e'
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==PIN,'Pinned review renderer changed'
code=SOURCE.read_text(encoding='utf-8')
old="H = Path(__file__).resolve().parent\nHOP = H.parents[1]"
new=f"H = Path({str(H)!r})\nHOP = Path({str(R/'art/hoplite')!r})"
assert code.count(old)==1;code=code.replace(old,new)
code=code.replace('REPO = H.parents[3]',f'REPO = Path({str(R)!r})')
code=code.replace("DIRECTION_RECEIPT = H / 'out/directions_aj.json'",f"DIRECTION_RECEIPT = Path({str(SOURCE.parent/'out/directions_aj.json')!r})")
code=code.replace('TEAM_RED = np.array((220, 57, 46)) / 255.0','TEAM_RED = np.array((.800, .109, .219))')
code=code.replace("'team_rgb': [220,57,46]","'team_rgb': [204,27.795,55.845], 'team_composition': 'native red multiplied in sRGB; saved PNG encoded once'")
old="rgb = b[:, :, :3] * (1 - amt + amt * TEAM_RED)"
new="linear = b[:, :, :3]\n            srgb = np.where(linear <= .0031308, 12.92*linear, 1.055*np.maximum(linear,0)**(1/2.4)-.055)\n            tinted = srgb * (1 - amt + amt * TEAM_RED)\n            rgb = np.where(tinted <= .04045, tinted/12.92, ((tinted+.055)/1.055)**2.4)"
assert code.count(old)==1;code=code.replace(old,new)
spec=importlib.util.spec_from_file_location('_r136_resources',R/'art/vanguard/game_ready_r135/resources.py');resources=importlib.util.module_from_spec(spec);spec.loader.exec_module(resources)
code=code.replace('            rs.render_to(bp)','            resources.require(out, minimum_commit=2*2**30, minimum_disk=2**30)\n            rs.render_to(bp)')
code=code.replace('            rs.render_to(mp)','            resources.require(out, minimum_commit=2*2**30, minimum_disk=2**30)\n            rs.render_to(mp)')
code=code.replace("'schema': 'hoplite_r36_native_motion_render/1'",f"'schema': 'vanguard_r136_native_motion_render/1', 'upstream_renderer_sha256': {PIN!r}")
exec(compile(code,str(SOURCE),'exec'),globals())

