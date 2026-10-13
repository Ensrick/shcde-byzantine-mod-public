"""Static clean starting geometry only, explicitly not a baked run preview."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
implementation = HERE.parent / 'run_mantle_r24/render.py'
code = implementation.read_text()
marker = 'namespace = dict(__file__=str(source),__name__=\'r24_native_review\')'
assert code.count(marker) == 1
replacement = '''marker = "    assert sha(a.source)==r['candidate_sha256']"
assert code.count(marker)==1
code=code.replace(marker,"""    startup=json.loads(a.source.with_name('startup.json').read_text())
    assert sha(a.source)==startup['candidate_sha256']
    r['candidate_sha256']=startup['candidate_sha256']
    for garment in r['garments']:
        if garment['role']=='mantle':
            garment['display']=garment['object']""")
marker="    scene=bpy.context.scene"
assert code.count(marker)==1
code=code.replace(marker,marker+"""
    for obj in scene.objects:
        for mod in obj.modifiers:
            if mod.type in ('CLOTH','COLLISION'):
                mod.show_viewport=mod.show_render=False""")
marker='cloth_baked=not a.precloth'
assert code.count(marker)==1
code=code.replace(marker,'cloth_baked=False,diagnostic_static_seed=True')
namespace = dict(__file__=str(source),__name__='r25_static_seed')'''
code = code.replace(marker, replacement)
exec(compile(code, str(implementation), 'exec'), dict(__file__=str(implementation), __name__='r25_initial_render'))
