"""Keep the extended blade inside the existing native RGB body-review camera."""
from pathlib import Path

source=Path(__file__).resolve().parent.parent/'foot_byzantine_attacks_r28/render_body.py'
code=source.read_text()
before='code = source.read_text()'
after="""code = source.read_text()
for before,after in {
    'camera.data.ortho_scale=8.8':'camera.data.ortho_scale=11.2',
    'ortho_scale=8.8,':'ortho_scale=11.2,',
    'target=Vector((0,-.25,2.7))':'target=Vector((0,-.7,2.7))',
}.items():
    assert code.count(before)==1,(before,code.count(before))
    code=code.replace(before,after)
"""
assert code.count(before)==1
code=code.replace(before,after)
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
