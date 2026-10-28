"""Approved material/style choices on the unchanged current action actor.

Read-only donors; temporary render scene only. This module does not choose an
appearance, key a bone, save a scene or implement shield attachment changes.
"""
from pathlib import Path
import bpy,json,sys
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(H.parent/'first_test_20261022'),str(R/'art/cataphract/review/variant_fit_finish_r114')]
import source_fit as sf
from materials import calibrated_gold,team_depth_copy,yellow_white_paint
n=sf.n
HORSE_ARMOR=['Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Cataphract_R8_Fitted_Throat_Neck_Armor','Cataphract_R9_Joined_Poll_Face_Armor','Cataphract_R13_Upper_Tail_Lamellar_Closure']
SCALE=['R97_Cataphract_R83_Full_Original_Torso','R97_Cataphract_R83_Full_Original_boots']
LAMELLAR=['Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2']
def donor_references():
    inp=n.read(H/'inputs.json');mats={};graphs={}
    for v in inp['coats']:
        sf.opened(R/v['scene'],v['sha256']);body=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'];m=body.material_slots[0].material
        mats[v['key']]={'scene':R/v['scene'],'name':m.name,'graph':n.graph(m)}
    d=inp['lamellar_horse_material_donor'];sf.opened(Path(d['scene']),d['sha256'])
    for name in HORSE_ARMOR:
        m=bpy.data.objects[name].material_slots[0].material;graphs[name]={'name':m.name,'graph':n.graph(m)}
    return {'coats':mats,'horse_lamellar':graphs,'lamellar_scene':Path(d['scene'])}
def append_materials(scene,names):
    # Avoid Blender4.4's documented current-file library self-append crash.
    if Path(bpy.data.filepath).resolve()==scene.resolve():return [bpy.data.materials[k] for k in names]
    with bpy.data.libraries.load(str(scene),link=False) as (a,b):
        assert set(names).issubset(set(a.materials)),('Missing approved material',str(scene),names)
        b.materials=list(names)
    assert all(b.materials)
    for m in b.materials:
        if not m.use_nodes:continue
        for node in m.node_tree.nodes:
            if node.type=='TEX_COORD' and node.object:
                current=bpy.context.scene.objects.get(node.object.name.rsplit('.00',1)[0])
                assert current,('Unresolved approved material coordinate frame',node.object.name)
                node.object=current
    return b.materials
class Session:
    """Load one action once; select every appearance from immutable native slots.

    This prevents repeated source reads, compounded tinting and Blender's mutable
    library-request-list trap. Geometry/actions are guarded once at each end;
    each selection checks its actual material slots and original hand.
    """
    def __init__(self,item,refs,donors,geometry_only=False):
        self.item=item;self.donors=donors;self.geometry_only=geometry_only
        scoped=dict(refs,helmet_materials=list(refs['helmet_materials']))
        assert all(isinstance(v,str) for v in scoped['helmet_materials'])
        self.update,self.actions,self.finger,_=sf.prepare(item,scoped,item['lance'])
        scene=bpy.context.scene;self.objects=list(scene.objects)
        # R92/R94/R97 prefixes differ between approved sources. Resolve the
        # current full-scale parts through the same exact semantic role helper
        # used by the accepted first-test producer, never a rest-file prefix.
        self.body_parts={'scale':[o.name for o in sf.parts().values()],
            'lamellar':[next(o.name for o in self.objects if o.type=='MESH' and o.name.endswith(suffix)) for suffix in LAMELLAR]}
        assert all(isinstance(v,list) and len(v)==2 and all(isinstance(name,str) for name in v) for v in self.body_parts.values())
        assert len(set(self.body_parts['scale']+self.body_parts['lamellar']))==4
        self.geometry={o.name:n.c.mesh_hash(o) for o in self.objects if o.type=='MESH'}
        self.slots={(o.name,i):slot.material for o in self.objects if o.type in ['MESH','CURVE'] for i,slot in enumerate(o.material_slots)}
        self.visibility={o.name:(o.hide_render,o.hide_viewport,o.hide_get()) for o in self.objects}
        self.source_graphs={} if geometry_only else {m.name:n.graph(m) for m in set(self.slots.values()) if m};self.cache={}
        if geometry_only:
            self.coats={'Black':None};return
        entries=donors['horse_lamellar'];names=list(dict.fromkeys(v['name'] for v in entries.values()));loaded=append_materials(donors['lamellar_scene'],names);mapping=dict(zip(names,loaded))
        self.horse_lamellar_materials={name:mapping[v['name']] for name,v in entries.items()}
        self.coats={key:append_materials(d['scene'],[d['name']])[0] for key,d in donors['coats'].items()}
        sys.path.insert(0,str(R/'art/horse/kenchoo_coats/six_coats_r49'))
        from material_coats import semantic_hair
        semantic_hair(bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'])
    def select(self,coat='Black',style='scale',finish='steel',owner_palette=1):
        assert coat in self.coats and style in ['scale','lamellar'] and finish in ['steel','fire_gilded'] and owner_palette in range(9)
        originals=set(self.objects)
        for o in list(bpy.context.scene.objects):
            if o not in originals and o.type in ['MESH','CURVE']:o.hide_render=True;o.hide_set(True)
        for o in self.objects:
            r,v,h=self.visibility[o.name];o.hide_render=r;o.hide_viewport=v;o.hide_set(h)
        body_names=self.body_parts['scale']+self.body_parts['lamellar']
        for name in body_names:
            o=bpy.data.objects[name];shown=name in self.body_parts[style]
            o.hide_render=not shown;o.hide_viewport=False;o.hide_set(not shown)
        roles={name:style for name in HORSE_ARMOR+body_names};roles.update({o.name:'helmet' for o in self.objects if o.name.endswith('Cataphract_Helmet')});roles['Cataphract_Mace']=style
        for o in self.objects:
            if o.type not in ['MESH','CURVE']:continue
            for i,slot in enumerate(o.material_slots):
                source=self.slots[o.name,i]
                if self.geometry_only:
                    slot.link='OBJECT';slot.material=source;continue
                if o.name in HORSE_ARMOR and i==0 and style=='lamellar':source=self.horse_lamellar_materials[o.name]
                if o.name=='Kenchoo_Body_CC0_Gaits_PROOF' and i==0:source=self.coats[coat]
                if source is None:slot.link='OBJECT';slot.material=None;continue
                role=roles.get(o.name);gold=finish=='fire_gilded' and role is not None and not(source.get('team_colour') or source.get('team_color_region'))
                key=(source.as_pointer(),role if gold else None,owner_palette==6)
                if key not in self.cache:
                    m=team_depth_copy(source,owner_palette==6)
                    if gold:m=calibrated_gold(m,role)
                    m['CAT_Source_Material_Name']=source.name
                    self.cache[key]=m
                slot.link='OBJECT';slot.material=self.cache[key]
        helmet=next(o for o in self.objects if not o.hide_render and o.name.endswith('Cataphract_Helmet'))
        assert all(slot.material is not None for slot in helmet.material_slots),'Helmet material missing; refuse export'
        assert n.c.digest(sf.coord(bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']).tolist())==self.finger
        return self.update,{'actions':self.actions,'finger':self.finger,'coat':coat,'style':style,'finish':finish,'owner_palette':owner_palette}
    def verify(self):
        assert all(n.c.mesh_hash(bpy.data.objects[k])==v for k,v in self.geometry.items()),'Original geometry/UV/skin changed'
        assert all(n.graph(bpy.data.materials[k])==v for k,v in self.source_graphs.items()),'Original native shader graph changed'
        assert all(n.action_hash(bpy.data.actions[k])==v for k,v in self.actions.items()),'Original source motion changed'
        assert n.c.digest(sf.coord(bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']).tolist())==self.finger
        assert n.sha(R/self.item['scene'])==self.item['sha256']
def prepare(item,refs,donors,**choices):
    session=Session(item,refs,donors);update,guard=session.select(**choices);session.verify();return update,guard
