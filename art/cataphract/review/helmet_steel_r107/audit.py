"""Native source preservation and ramp-aware material fingerprints."""
from pathlib import Path
import bpy, sys, hashlib
R=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'))
import common as c

def shader(m,ignore_tone=False):
    ramps={n.name:{'mode':n.color_ramp.color_mode,'interpolation':n.color_ramp.interpolation,
        'hue_interpolation':n.color_ramp.hue_interpolation,
        'elements':[(e.position, None if ignore_tone and n.name=='R33_Worn_Steel_Tone' else list(e.color)) for e in n.color_ramp.elements]}
        for n in m.node_tree.nodes if n.type=='VALTORGB'} if m.node_tree else {}
    attrs={n.name:{k:getattr(n,k) for k in ['blend_type','data_type','operation','clamp','clamp_factor','clamp_result','invert','space','uv_map','interpolation','extension','projection','noise_dimensions','normalize'] if hasattr(n,k)} for n in m.node_tree.nodes} if m.node_tree else {}
    return c.digest({'base':c.material_hash(m),'ramps':ramps,'attributes':attrs})

def curve(f):
    return {'path':f.data_path,'index':f.array_index,'extrapolation':f.extrapolation,
      'points':[(list(k.co),list(k.handle_left),list(k.handle_right),k.handle_left_type,k.handle_right_type,k.interpolation,k.easing) for k in f.keyframe_points]}

def snapshot():
    s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
    objects={o.name:c.state(o) for o in s.objects}
    # The only declared difference is the visible helmet's two OBJECT slots.
    objects['R93_Cataphract_Helmet']['materials']='DECLARED_HELMET_SLOTS'
    return {'objects':c.digest(objects),
      'meshes':{o.name:c.mesh_hash(o) for o in s.objects if o.type=='MESH'},
      'rigs':{o.name:c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'},
      'actions':{a.name:c.digest([curve(f) for f in a.fcurves]) for a in bpy.data.actions},
      'original_materials':{m.name:shader(m) for m in bpy.data.materials if not m.name.startswith('R107_')},
      'images':{im.name:c.digest({'size':list(im.size),'source':im.source,'colorspace':im.colorspace_settings.name,
                  'packed_sha':hashlib.sha256(im.packed_file.data).hexdigest() if im.packed_file else None}) for im in bpy.data.images}}

def motion():
    rows=[];s=bpy.context.scene
    for f in [0,.5,8,20,32,40,56,70,84,99.5,100]:
        s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
        rows.append({'frame':f,'rigs':{o.name:c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'},
                     'objects':c.digest({o.name:c.matrix(o.matrix_world) for o in s.objects})})
    s.frame_set(0);bpy.context.view_layer.update()
    return rows
