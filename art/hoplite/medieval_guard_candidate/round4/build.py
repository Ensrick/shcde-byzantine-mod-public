"""Remove the guard shoulder assembly and attached straps from frozen R3."""
import json,sys,hashlib
from pathlib import Path
import bpy,bmesh
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parents[1]/'actions'),str(HERE.parents[1]/'gear'),str(HERE.parents[1]/'sprites')]
import b1_common as b1
import b2_common as b2
import b3_common
import beard_variant
import render_sprites as rs
PART='Hoplite_Guard_Torso'
REMOVED=set(range(107,147))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 base=HERE.parent/'round3/hoplite_guard_refit_r3.blend';old=json.loads((base.parent/'manifest.json').read_text())
 assert Path(bpy.data.filepath).resolve()==base.resolve() and sha(base)==old['candidate_sha256']
 protected=[o for o in bpy.data.objects if o.name not in {PART,'Hoplite_Guard_Undershirt'}];digest=beard_variant.protected_digest(protected)
 obj=bpy.data.objects[PART];obj.data=obj.data.copy()
 selection=[p for p in obj.data.polygons if p.material_index==3]
 ids={v for p in selection for v in p.vertices}
 cs={obj.data.attributes['guard_source_component'].data[i].value for i in ids}
 assert len(selection)==7484 and len(ids)==7543 and cs==REMOVED
 removed_faces=[obj.data.attributes['guard_source_face'].data[p.index].value for p in selection]
 bm=bmesh.new();bm.from_mesh(obj.data)
 bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index==3],context='FACES')
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
 bm.to_mesh(obj.data);bm.free();obj.data.update()
 assert len(obj.data.vertices)==60362 and len(obj.data.polygons)==60360
 assert set(p.material_index for p in obj.data.polygons)=={5}
 # The removed armor had covered cut-away original cloth pads. Restore that actual
 # underlying shirt, using its existing brown material, so removal leaves no open seams.
 shirt=bpy.data.objects['Hoplite_Guard_Undershirt'];shirt_materials=list(shirt.data.materials)
 old_cloth_faces=len(shirt.data.polygons)
 shirt.data=bpy.data.objects['Male_Peasant_Body'].data.copy()
 bm=bmesh.new();bm.from_mesh(shirt.data)
 bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index==0],context='FACES')
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
 bm.to_mesh(shirt.data);bm.free();shirt.data.update()
 assert len(shirt.data.materials)==len(shirt_materials)
 for i,material in enumerate(shirt_materials):shirt.data.materials[i]=material
 assert set(p.material_index for p in shirt.data.polygons)=={1}
 assert len(shirt.data.polygons)-old_cloth_faces==452
 assert beard_variant.protected_digest(protected)==digest
 candidate=HERE/'hoplite_guard_no_shoulders_r4.blend';bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
 actions={k:{**r,'render_source':'../medieval_guard_candidate/round3/'+k+'.json'} for k,r in old['actions'].items()}
 m={'object':beard_variant.OBJECT,'variant':'black_beard','candidate':str(candidate),'candidate_sha256':sha(candidate),
    'source':str(base),'source_sha256':sha(base),'protected_object_sha256':digest,'builder_sha256':sha(Path(__file__)),
    'removed':{'source_material_slot':3,'source_components':sorted(REMOVED),'faces':len(selection),'vertices':len(ids),'source_face_ids_plus_one':removed_faces,
               'description':'All donor pauldrons/lames, leather shoulder cover, crossing shoulder straps, their buckle and rivets'},
    'retained':{'faces':60360,'vertices':60362,'material_slot':5,'description':'R3 fitted lamellar torso and waist belt; exact original retained geometry, UVs and skin weights'},
    'cloth_restored':{'object':shirt.name,'source':'Male_Peasant_Body material 1','source_faces_restored':452,'faces':len(shirt.data.polygons),'vertices':len(shirt.data.vertices),'material':'Existing Guard_Brown_Undershirt; original cloth coordinates/UV/weights'},
    'actions':actions,'status':'Author requests removal of failed shoulder pieces and their belts; exact torso/waist retained; author review pending; no atlas/install'}
 (HERE/'manifest.json').write_text(json.dumps(m,indent=2),encoding='utf-8')
 print('## R4 saved: removed',len(selection),'shoulder/strap faces;',len(obj.data.polygons),'torso/belt faces retained',flush=True)
if __name__=='__main__':main()
