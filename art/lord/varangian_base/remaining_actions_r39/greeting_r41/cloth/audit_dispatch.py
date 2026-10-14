"""Original V8 saved contacts/half replay/source checks, greeting owned roots."""
from case_common import c,OWN,PIPE,load
def main():
    load('owned_process',OWN/'owned_process.py')
    original=PIPE/'saved_audit_v8/run_saved_audit_v8.py';text=original.read_text(encoding='utf-8')
    c.require(text.count("'gate_seconds': 600.")==1 and text.count('now - gate_start < 600')==1,'Saved observer startup deadline adapter differs')
    text=text.replace("'gate_seconds': 600.","'gate_seconds': 300.").replace('now - gate_start < 600','now - gate_start < 300')
    old="            def factory():\n                return subprocess.Popen"
    new="            def factory():\n                fresh=api.ram()\n                c.require(fresh>=6. and time.monotonic()-gate_start<300, 'Fresh saved observer6GiB/300s gate refused before child')\n                record['actual_pre_popen_available_gib']=fresh\n                return subprocess.Popen"
    c.require(text.count(old)==1,'Exact original observer factory missing');text=text.replace(old,new)
    module=load('_r41_greeting_original_saved_dispatch',original,text);module.OWN=OWN
    return module.main()
if __name__=='__main__':raise SystemExit(main())
