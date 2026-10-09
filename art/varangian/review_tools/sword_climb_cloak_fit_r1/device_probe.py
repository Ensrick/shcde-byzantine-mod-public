"""Read native Cycles device availability; no saved host preferences."""
import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
p=bpy.context.preferences.addons['cycles'].preferences
rows=[]
for kind in ('OPTIX','CUDA'):
 try:
  p.compute_device_type=kind;p.get_devices();rows.append(dict(kind=kind,devices=[dict(name=d.name,type=d.type,id=d.id) for d in p.devices]))
 except Exception as e:rows.append(dict(kind=kind,error=str(e)))
record('device_probe.json',dict(devices=rows,host_preferences_saved=False));print('DEVICE_PROBE',rows,flush=True)
