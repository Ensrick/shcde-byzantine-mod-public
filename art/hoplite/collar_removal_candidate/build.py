"""Remove only the standalone front throat bib from the approved helmet look."""
import hashlib
import json
import sys
from pathlib import Path
import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'gear'))
import beard_variant

TARGET = 'Byzantine_Mail_Gorget'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    source = HERE.parent/'helmet_shape_candidate/round2/hoplite_convex_fitted_r2.blend'
    provenance = json.loads((source.parent/'manifest.json').read_text(encoding='utf-8'))
    assert Path(bpy.data.filepath).resolve() == source.resolve()
    assert sha(source) == provenance['candidate_sha256']
    bib = bpy.data.objects[TARGET]
    assert bib.type == 'MESH' and not bib.children
    assert len(bib.data.vertices) == 68 and len(bib.data.polygons) == 48
    assert bib.parent.name == 'Shared_Humanoid_CC0_Rig'
    assert {g.name for g in bib.vertex_groups} == {'spine_03', 'neck_01'}
    protected = [o for o in bpy.data.objects if o != bib]
    digest = beard_variant.protected_digest(protected)
    before_names = {o.name for o in bpy.data.objects}
    actions = [(a.name, a.as_pointer()) for a in bpy.data.actions]
    bpy.data.objects.remove(bib, do_unlink=True)
    assert {o.name for o in bpy.data.objects} == before_names-{TARGET}
    assert actions == [(a.name, a.as_pointer()) for a in bpy.data.actions]
    assert digest == beard_variant.protected_digest(list(bpy.data.objects))
    output = HERE/'hoplite_no_throat_bib.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)
    manifest = {'object': beard_variant.OBJECT, 'variant': 'black_beard',
                'candidate': str(output), 'candidate_sha256': sha(output),
                'source': str(source), 'source_sha256': sha(source),
                'approved_helmet_commit': '7295f87', 'source_provenance': provenance,
                'removed_object': TARGET, 'removed_vertices': 68, 'removed_polygons': 48,
                'protected_other_objects_sha256': digest,
                'builder_sha256': sha(Path(__file__)),
                'status': 'Throat bib removed as instructed 2026-10-01; approved helmet, beard and motions retained; no install'}
    (HERE/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print('## Removed only',TARGET,'68 vertices / 48 faces; remaining object fingerprint unchanged',flush=True)

if __name__ == '__main__':
    main()
