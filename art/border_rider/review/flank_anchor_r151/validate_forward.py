from pathlib import Path
O=Path(__file__).resolve().parent
code=(O/'validate.py').read_text();assert code.count("O/'saved_audit.json'")==1
exec(compile(code.replace("O/'saved_audit.json'","O/'saved_audit_forward.json'"),str(O/'validate.py'),'exec'))
