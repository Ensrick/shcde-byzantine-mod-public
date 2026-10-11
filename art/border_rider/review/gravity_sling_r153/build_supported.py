"""C: native drape on cuff pins and small shoulder bearing, supported rigid pole."""
from pathlib import Path
import sys
O=Path(__file__).resolve().parent
sys.path.insert(0,str(O))
text=(O/'build_contact.py').read_text(encoding='utf-8')
text=text.replace("exec(compile(source,str(Path(__file__).resolve().parent/'build_physics.py'),'exec'))", "")
exec(compile(text,str(O/'build_contact.py'),'exec'))
changes={
 "import body_sling_clean as seed":"import body_sling_clean as seed\nimport contact_guide\nold_guides={q['id']:q for q in json.loads((OLD/'fitting_manifest_clean.json').read_bytes())['sources']}",
 "parts=[]\n  for n in collider_names:":"parts=[]\n  for n in collider_names:",
 "polep=(Vector((0,0,1)).rotation_difference(Vector(axis)).to_matrix());":"bottom,axis,gap=contact_guide.fit(ident,j,tr,to,rot,off,parts,raw,old_guides,axes[-1] if axes else None);\n  polep=(Vector((0,0,1)).rotation_difference(Vector(axis)).to_matrix());",
 "pin.add(list(range(3))+list(range(len(ob.data.vertices)-3,len(ob.data.vertices))),1.,'REPLACE')":"pin.add(list(range(3))+list(range(len(ob.data.vertices)-3,len(ob.data.vertices))),1.,'REPLACE');pin.add(list(range(13*3,16*3)),.70,'REPLACE')",
 "_Gravity_R153B.blend":"_Gravity_R153C.blend",
 "ident+'_build_B.json'":"ident+'_build_C.json'",
 "native_B_'+ident+'.npz":"native_C_'+ident+'.npz",
 "Shaft cuff attachments ONLY":"Shaft cuffs and small shoulder bearing",
 "pinned only at shaft cuffs":"pinned at shaft cuffs and small shoulder bearing",
}
for a,b in changes.items():
 assert source.count(a)==1,(a,source.count(a))
 source=source.replace(a,b)
exec(compile(source,str(O/'build_physics.py'),'exec'))
