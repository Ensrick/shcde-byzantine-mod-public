"""Lord rebuild step 1 (Claude, 2026-10-05): bake the approved Lord look to the base rest pose.

Author decision 2026-10-05 (DESIGN.md, 1396b401): keep every Lord visual asset, scrap all
Lord animation, rebuild on a fresh Quaternius base the way the working units are built.

Run headless on the approved-look scene (R20 review, per the R21 hand-off: "keep its
materials, purple pants and stable R19 jacket"):
  blender -b D:/CodexArtBackups/lord-attack-r20/Lord_R20_Soft_Crouched_Attack_REVIEW.blend \
    --python art/lord/rebuild/extract_assets.py -- <out_dir>

The R20 rig's 65 standard bones have exactly the base's rest matrices (inventory.py), so
evaluating every visible mesh with the rig in REST position and every "stature" (height
stretch) modifier off gives each asset in the shared base's rest space. Pre-armature bind
corrections and the enabled fit modifiers stay on, so each asset keeps its approved fit.
The R43 cape has no modifiers; its stored coordinates include the height stretch, which is
undone with the R5 inverse mapping. Vertex weights are not kept: build_lord.py re-skins
every asset from the base body the standard way.

Writes <out_dir>/Lord_Assets_Rest.blend (one object per asset, world-space geometry,
materials and UVs kept) and assets_manifest.json. The R20 scene is not saved.
"""
import bpy, hashlib, json, sys
from pathlib import Path

OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=True)
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / 'animation_review'), str(HERE.parents[1] / 'tools')]
import guard_attachment_bindings as bindings

src = Path(bpy.data.filepath)
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
rig.data.pose_position = 'REST'
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    for m in ob.modifiers:
        m.show_viewport = m.show_render
        if 'stature' in m.name.lower():
            m.show_viewport = m.show_render = False
bpy.context.view_layer.update()

SKIP = {'Ground'}
CAPE = 'Lord_R43_Settled_Cape'
keep = [ob for ob in bpy.data.objects if ob.type == 'MESH' and not ob.hide_render and ob.name not in SKIP]
# The solver-resolution cape sheet is hidden in R20 but is the cloth input; keep it hidden.
extra_hidden = [bpy.data.objects[n] for n in ('Lord_R43_Gravity_Cape',) if n in bpy.data.objects]

coll = bpy.data.collections.new('Lord_Rebuild_Assets')
bpy.context.scene.collection.children.link(coll)
dg = bpy.context.evaluated_depsgraph_get()
manifest = {'source': str(src), 'source_sha256': hashlib.sha256(src.read_bytes()).hexdigest(), 'objects': {}}
for ob in keep + extra_hidden:
    if ob.name == CAPE or ob in extra_hidden:
        me = ob.data.copy()
        me.transform(ob.matrix_world)
        for v in me.vertices:
            v.co = bindings.inverse_height(v.co)
        how = 'raw R43 coordinates, inverse R5 height mapping'
    else:
        ev = ob.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
        me.transform(ev.matrix_world)
        how = 'evaluated at rig REST, stature modifiers off'
        # Pieces with no stature modifier of their own (R14 torso armour, belt, buckle, waist
        # cushion, R42 clasp parts) were fitted directly onto the stretched body, so their
        # stored geometry is in the stretched space: undo the stretch for them too. Author
        # 2026-10-05 on the first rebuild: "the torso and shoulder [pieces] are clipping with his head".
        if ob.name != 'Lord_Drawn_Spathion' and not any('stature' in m.name.lower() for m in ob.modifiers):
            for v in me.vertices:
                v.co = bindings.inverse_height(v.co)
            how = 'evaluated at rig REST; fitted in stretched space, inverse R5 height mapping'
    me.name = 'Rest_' + ob.name
    new = bpy.data.objects.new('Rest_' + ob.name, me)
    coll.objects.link(new)
    new.hide_render = ob in extra_hidden
    zs = [v.co.z for v in me.vertices]
    manifest['objects'][new.name] = dict(source_object=ob.name, how=how, verts=len(me.vertices),
                                         faces=len(me.polygons), materials=[m.name if m else None for m in me.materials],
                                         z_range=[round(min(zs), 4), round(max(zs), 4)], hidden=ob in extra_hidden)
    print('## baked', new.name, len(me.vertices), round(min(zs), 3), round(max(zs), 3), flush=True)

# Note (2026-10-05): the arm pieces look bent forward at rest, but so does the shared base's
# own rest pose (the spearman candidate's forearms rest forward). A per-bone fit of the
# Lord's arm mesh to the base arm mesh moved it only 2.4 mm on average, so no arm
# correction is applied: this bake is already in the base rest space.

path = OUT / 'Lord_Assets_Rest.blend'
bpy.data.libraries.write(str(path), {coll, *coll.objects}, fake_user=True, compress=True)
manifest['library'] = str(path)
manifest['library_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
(OUT / 'assets_manifest.json').write_text(json.dumps(manifest, indent=1))
print('## wrote', path, len(manifest['objects']), 'objects', flush=True)
