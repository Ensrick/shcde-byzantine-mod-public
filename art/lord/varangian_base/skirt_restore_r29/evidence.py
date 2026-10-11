"""Strict evidence serialization at Blender/NumPy-to-JSON boundaries."""
import json
from pathlib import Path
def numeric_default(value):
 if isinstance(value,Path):return str(value)
 if type(value).__module__.split('.')[0]=='numpy':
  if hasattr(value,'tolist'):return value.tolist()
  if hasattr(value,'item'):return value.item()
 raise TypeError('Unsupported evidence value: '+type(value).__name__)
def write_evidence(path,value):
 text=json.dumps(value,default=numeric_default,allow_nan=False,indent=2)
 Path(path).write_text(text,encoding='utf-8')
 assert json.loads(Path(path).read_text(encoding='utf-8'))==json.loads(text)
