"""Extract existing accepted shield paint geometry, without changing its scenes."""
import bpy,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[3]
O=Path('C:/CodexArtReviews/vanguard-r125');O.mkdir(parents=True,exist_ok=True)
cat=json.loads((R/'art/cataphract/shields/catalog.json').read_text())
records=[]
for entry in cat['entries']:
    if entry['shape']!='almond_kite':continue
    p=R/entry['library'];assert hashlib.sha256(p.read_bytes()).hexdigest()==entry['library_sha256']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(p),link=False) as (src,dst):dst.objects=list(src.objects)
    for ob in dst.objects:bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    board=bpy.data.objects[entry['objects']['board']];paint=bpy.data.objects[entry['objects']['paint']]
    bp=[board.matrix_world@v.co for v in board.data.vertices]
    # The donor front is its thinnest axis. Use complete board bounds, never
    # the motif bounds, so the author's original margins are preserved.
    spans=[max(v[a] for v in bp)-min(v[a] for v in bp) for a in range(3)]
    front_axis=min(range(3),key=lambda a:spans[a]);axes=[a for a in range(3) if a!=front_axis]
    vertical=max(axes,key=lambda a:spans[a]);horizontal=next(a for a in axes if a!=vertical)
    bounds=[[min(v[a] for v in bp),max(v[a] for v in bp)] for a in [horizontal,vertical]]
    co=[paint.matrix_world@v.co for v in paint.data.vertices]
    def uv(v):return [(v[a]-lo)/(hi-lo) for a,(lo,hi) in zip([horizontal,vertical],bounds)]
    records.append({'key':entry['key'].split('/')[1],'source':str(p),'source_sha256':entry['library_sha256'],'paint_color':entry['paint_color'],'bounds':bounds,'projection_axes':[horizontal,vertical],'polygons':[[uv(co[i]) for i in f.vertices] for f in paint.data.polygons]})
(O/'motif_geometry.json').write_text(json.dumps(records)+'\n')
print('EXTRACTED',[(r['key'],len(r['polygons']),r['projection_axes']) for r in records])
