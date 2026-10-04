import bpy,json
from pathlib import Path
H=Path(__file__).resolve().parent;m=json.loads((H/'manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=m['source']);me=bpy.data.objects[m['changed_object']].data
for a in me.attributes:
 if 'normal' in a.name:
  print('## normal data',a.name,a.data_type,a.domain,len(a.data),[p.identifier for p in a.data[0].bl_rna.properties],repr(getattr(a.data[0],'value',None)),repr(getattr(a.data[0],'vector',None)),flush=True)
