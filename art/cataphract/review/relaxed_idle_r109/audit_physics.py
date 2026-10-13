"""Read actual native cache, all cloth settings and active scene effectors."""
from pathlib import Path
import bpy,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
rec=read(H/'head_turn_setup_receipt.json');p=R/rec['setup'];assert sha(p)==rec['setup_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p))
ob=bpy.data.objects['R109_Current_Idle_Cloth'];cloth=next(m for m in ob.modifiers if m.type=='CLOTH')
def props(x):
    out={}
    for prop in x.bl_rna.properties:
        if prop.identifier=='rna_type':continue
        val=getattr(x,prop.identifier)
        if isinstance(val,(str,int,float,bool)) or val is None:out[prop.identifier]=val
        elif isinstance(val,bpy.types.ID):out[prop.identifier]=val.name
        elif hasattr(val,'name'):out[prop.identifier]=val.name
    return out
report={'setup_sha256':rec['setup_sha256'],'cache':props(cloth.point_cache),
        'settings':props(cloth.settings),'weights':props(cloth.settings.effector_weights),
        'collisions':props(cloth.collision_settings),
        'effectors':[{ 'name':o.name,'field':props(o.field)} for o in bpy.context.scene.objects if o.field and o.field.type!='NONE'],
        'rest_pattern_index':list(ob.data.shape_keys.key_blocks).index(cloth.settings.rest_shape_key),
        'rest_pattern_geometry_sha256':c.digest([list(v.co) for v in cloth.settings.rest_shape_key.data]),
        'shape_keys_total':len(ob.data.shape_keys.key_blocks)}
(H/'physics_audit_C.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
print('## R109 native physics/cache audited',report['cache'],flush=True)
