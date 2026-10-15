"""Original V7 output/resource guards with greeting paths and retained-handle fix."""
import sys
from case_common import c,OWN,PIPE,load
def main():
    # Initial/path identity and every physical/completion check remain in V7.
    load('owned_process',OWN/'owned_process.py')
    original=PIPE/'dispatch_v7/dispatch_v7.py';text=original.read_text(encoding='utf-8')
    c.require(text.count("'gate_seconds': 600.")==1 and text.count('now - gate_start < 600')==1,'Startup deadline adapter differs')
    text=text.replace("'gate_seconds': 600.","'gate_seconds': 300.").replace('now - gate_start < 600','now - gate_start < 300')
    old="            def factory():\n                return subprocess.Popen"
    new="            def factory():\n                fresh=api.ram()\n                c.require(fresh>=6. and time.monotonic()-gate_start<300, 'Fresh launch6GiB/300s gate refused before child')\n                record['actual_pre_popen_available_gib']=fresh\n                return subprocess.Popen"
    c.require(text.count(old)==1,'Exact original native factory missing');text=text.replace(old,new)
    module=load('_r41_greeting_original_dispatch',original,text);module.OWN=OWN
    return module.main()
if __name__=='__main__':raise SystemExit(main())
