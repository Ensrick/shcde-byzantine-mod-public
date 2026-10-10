"""Pinned production renderer with two explicit approved-dig adaptations.

Use the receiving rig's active action and existing prepared appearance. Keeps
all shovel/dirt object actions. Preserves source bytes and the original renderer.
"""
import hashlib
from pathlib import Path

H = Path(__file__).resolve().parent
R = H.parents[2]
PROVIDER = R/'art/vanguard/game_ready_r135/render.py'
EXPECTED = '739c7117f749f31beb7b2b16805d05a1f576da6477709b546b68926c713cd4ba'

def adapted():
    assert hashlib.sha256(PROVIDER.read_bytes()).hexdigest() == EXPECTED
    text = PROVIDER.read_text(encoding='utf-8')
    edits = [
        ("H=Path(__file__).resolve().parent;R=H.parents[2]",
         "H=Path(__file__).resolve().parents[1]/'game_ready_r135';R=H.parents[2]"),
        ("bpy.ops.wm.open_mainfile(filepath=g['scene']);scene=bpy.context.scene;action=bpy.data.actions[g['action']]",
         "bpy.ops.wm.open_mainfile(filepath=g['scene']);scene=bpy.context.scene;rig=bpy.data.objects[g['rig']];action=rig.animation_data.action;assert action is not None"),
        ("paint.install(patterns[0]);spat.fit();fitter.apply();brightness.apply();paint.set_team(None)",
         "assert g['appearance_prepared'];check=json.loads((O/'native_facing.json').read_text());assert check['passed'] and check['sourceSha256']==g['sha256'] and check['planSha256']==sha(a.plan) and check['facingScriptSha256']==sha(R/'art/vanguard/game_ready_r137/facing.py') and check['auditScriptSha256']==sha(R/'art/vanguard/game_ready_r137/check_native_facing.py');assert any(brightness.NODE in m.node_tree.nodes for m in bpy.data.materials if m.node_tree and m.get('team_colour'));paint.set_pattern(patterns[0]);paint.set_team(None);facing=mod('dig_facing137',R/'art/vanguard/game_ready_r137/facing.py');facing.bind(table)")
    ]
    for old, new in edits:
        assert text.count(old) == 1, ('changed provider contract', old)
        text = text.replace(old, new)
    compile(text, str(PROVIDER), 'exec')
    return text

if __name__ == '__main__':
    exec(compile(adapted(), str(PROVIDER), 'exec'), globals())
