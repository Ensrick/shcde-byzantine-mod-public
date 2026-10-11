"""Current standard artwork on the native frozen-cloth Icon Bearer provider."""
import ast,json,sys,math
from pathlib import Path
import bpy
sys.path[:0]=[str(Path(__file__).parent),str(Path(__file__).resolve().parents[3]/'runtime/preview/tools'),
             str(Path(__file__).resolve().parents[3]/'art/hoplite/sprites'),
             str(Path(__file__).resolve().parents[3]/'art/tools')]
import review_common as c
import unit_icon_bearer_final as unit
import render_sprites as rs

# The production renderer has an unconditional command-line entry point. Load
# just its unchanged mask definitions, as its other source review tools do.
renderer=c.ROOT/'runtime/preview/tools/render_identity_sprites.py'
tree=ast.parse(renderer.read_text())
definitions=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in ('emission','TeamMask')]
assert len(definitions)==2
mask_scope={'bpy':bpy,'TEAM':(1,0,0,1)}
exec(compile(ast.Module(body=definitions,type_ignores=[]),str(renderer),'exec'),mask_scope)

assert c.sha(unit.BLEND)==unit.SHA
bpy.ops.wm.open_mainfile(filepath=str(unit.BLEND))
cfg=json.loads((c.ROOT/'art/hoplite/sprites/sprite_config.json').read_text())
rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset'])
cam=rs.Camera(cfg);pose=unit.Posing();pose.pose('idle',1,False)
table=bpy.data.objects['Shared_Humanoid_Height'];table.rotation_euler.z=0
sc=c.gpu(24)
# One alpha pixel differed in the first paired native-facing trial. Use a
# fixed sample count to remove adaptive stopping as a possible variable;
# the original failed pair is retained in the external sampling audit.
sc.cycles.use_adaptive_sampling=False
materials=[bpy.data.materials[n] for n in ('IB_R39_Eagle_Gold_Print','IB_Banner_Gold')]
edits,audit=c.audit_apply('IconBearer','eagle',materials);c.artwork.restore(edits)
rows=[]
for view,angle in [('quarter',-35),('rear',160),('native3',0),('native5',-90)]:
    if view.startswith('native'):
        cam=rs.Camera(cfg);table.rotation_euler.z=math.radians(angle)
    else:
        table.rotation_euler.z=0;c.camera((.12,-.02,1.50),angle,8,3.6,(420,600))
    bpy.context.view_layer.update()
    base=c.OUT/'IconBearer/raw/eagle'/view
    renders=[c.render(base/'gold.png')]
    edits,_=c.audit_apply('IconBearer','eagle',materials)
    renders.append(c.render(base/'white.png'));c.artwork.restore(edits)
    # The unit provider already trims fully transparent paper faces for its
    # native mask. Keep that actual mask path rather than an opaque rectangle.
    mask=mask_scope['TeamMask']()
    visible=[o for o in sc.objects if o.type=='MESH' and not o.hide_render]
    mask.apply(visible);sc.view_settings.view_transform='Raw'
    mask_image=c.render(base/'mask.png');mask.restore();sc.view_settings.view_transform='Standard'
    rows.append({'pattern':'eagle','view':view,'source':str(unit.BLEND),'source_sha256':unit.SHA,
                 'exact_restore':True,'renders':renders,'masks':[mask_image],**audit})
    print('ICON BEARER GOLD / WHITE',view,flush=True)
pose.restore();assert c.sha(unit.BLEND)==unit.SHA
c.write_receipt('IconBearer',rows)
