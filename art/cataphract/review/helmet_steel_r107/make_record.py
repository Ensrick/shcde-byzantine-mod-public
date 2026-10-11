"""Derive the existing guarded row recorder with this round's exact scope."""
from pathlib import Path
import ast
H=Path(__file__).resolve().parent
code=(H.parent/'forward_height_armor_r106/record.py').read_text(encoding='utf8')
start=code.index("code=(R/'art/cataphract/review/sprite_pilot_r96/record.py')")
end=code.index("board=runpy.run_path",start)
function='''def spans(text):
 decoder=json.JSONDecoder();stack=[];quoted=False;escaped=False;found=[];ids=[]
 targets={'U-CAT':'current_parts','U-CAT-03':'evidence'}
 for i,ch in enumerate(text):
  if quoted:
   if escaped:escaped=False
   elif ch=='\\\\':escaped=True
   elif ch=='"':quoted=False
   continue
  if ch=='"':quoted=True
  elif ch=='{':stack.append(i)
  elif ch=='}':
   begin=stack.pop();obj,end=decoder.raw_decode(text,begin);assert end==i+1
   ident=obj.get('id')
   if ident not in targets:continue
   key=targets[ident];matches=[]
   for m in re.finditer('"'+key+'"\\\\s*:\\\\s*',text[begin:i+1]):
    start=begin+m.end();value,stop=decoder.raw_decode(text,start)
    if value==obj[key]:matches.append((start,stop,value))
   assert len(matches)==1,(ident,key,len(matches));found+=matches;ids.append(ident)
 assert set(ids)==set(targets) and len(ids)==2
 return found
'''
code=code[:start]+function+code[end:]
start=code.index('note=');end=code.index('\ndef owned',start)
note=' R107 helmet steel PROPOSED; art/cataphract/review/helmet_steel_r107/README.md. Author finds both helmets a tad dark; private copies of the two actual helmet materials brighten only their original worn-steel tone ramp. Original texture/normal/wear, metallic/roughness, geometry, team assignments and R106 action/grip/shield/horse/cloth unchanged. Saved native preservation and 11 pose samples verified; matched lamellar/scale and native-density review self-inspected, exact private backup. Receipt failure retained and read-only recovery verified. Author tone verdict, other source propagation, final sprites and game acceptance remain open; no runtime/export/install.'
code=code[:start]+'note='+repr(note)+code[end:]
code=code.replace('R106 forward-thrust height PROPOSED','R107 helmet steel PROPOSED')
code=code.replace("['U-CAT-02','U-CAT-03','U-CAT-05']","['U-CAT-03']").replace('assert count==4','assert count==2')
code=code.replace('Cataphract R106 RESULT','Cataphract R107 RESULT')
start=code.index('msg.write_text(');end=code.index('\ntree=git',start)
message='art(cataphract): slightly brighten helmet steel\n\nAdjust only the native worn-steel ramps on two private helmet materials.\nPreserve original textures, wear, metallic/roughness, model and R106 action.\nSaved native preservation, matched lamellar/scale material review and exact\nprivate backup. Retain receipt failure and read-only recovery evidence.\nAuthor review pending; no sprites/runtime/export/install.\n\nAgent: Sol (ChatGPT Codex)\n'
code=code[:start]+"msg.write_text("+repr(message)+",encoding='utf8')"+code[end:]
ast.parse(code)
assert not (H/'record.py').exists()
(H/'record.py').write_text(code,encoding='utf8')
print('Guarded private-index recorder generated for parent and U-CAT-03 only.')
