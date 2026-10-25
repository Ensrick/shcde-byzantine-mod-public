"""Replay the exact complete A checks against B with separate reports."""
import runpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import common
# Existing checker reads manifest.json; redirect only this one owned input.
original_read=Path.read_text
def read(self,*args,**kwargs):
    if self==common.S/'manifest.json':return original_read(common.S/'manifest_b.json',*args,**kwargs)
    return original_read(self,*args,**kwargs)
Path.read_text=read
original=common.record
def record(name,value):
    original({'baseline_contacts.json':'baseline_contacts_b.json','native_checks_a.json':'native_checks_b.json'}[name],value)
common.record=record
runpy.run_path(str(common.H/'checks.py'),run_name='__main__')
