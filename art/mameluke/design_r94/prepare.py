"""Record the scoped request and accepted checkpoint before native work."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
ART = HERE.parent
SHARED = HERE.parents[2].parent/'shcde-byzantine-mod'
source = json.loads((ART/'design_r93/scene_receipt.json').read_text(encoding='utf-8'))
record = dict(source_scene=source['scene'], source_sha256=source['scene_sha256'], source_commit='88d87eb1',
    author_statement="Good enough, let's continue by getting the armor color and trim for this one ready",
    acceptance='R93 shown static head/neck repair accepted sufficiently to proceed; no motion or game approval.',
    change='Expose and review inherited warm, blue-grey, dark ruddy, muted brass and charcoal finishes, each with gold/silver trim, on corrected scale body and matching horse.',
    protect='All R93 meshes/UVs/weights/packed normals, head pose, hands, mounts, rigs, clips, textures, cloth and original shader graphs.',
    allowed='Existing per-object material set bindings and scope metadata; no mesh or shader alteration.',
    deferred='Motion adaptation, other team/horse/loadout combinations, sprite export, integration and game QA.')
destination = HERE/'intake.json'
assert not destination.exists()
destination.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
approval = ART/'design_r93/author_approval.json'
assert not approval.exists()
approval.write_text(json.dumps(dict(scene_sha256=source['scene_sha256'], source_commit='88d87eb1',
    author_statement=record['author_statement'], date='2026-10-11', scope=record['acceptance']), indent=2) + '\n', encoding='utf-8')
line = '2026-10-11 Sol CLAIM R94 Mameluke corrected scale color/trim: R93 shown static head/neck repair accepted to proceed by author (Good enough). Own private design_r94 with unchanged R93 native; verify/render existing five finish families x gold/silver including matched horse and equipment. Root owns native/media/tracking, r94_palette_audit owns review_audit only. No geometry/pose/texture/shared Cataphract/runtime/game/desktop changes.'
for path in [ART/'DESIGN.md', ART/'TRACKER.md', SHARED/'WORK_LOG.md']:
    with path.open('a', encoding='utf-8') as stream:
        stream.write('\n' + line + '\n')
print('R94 request, R93 limited author approval and private ownership recorded.')
