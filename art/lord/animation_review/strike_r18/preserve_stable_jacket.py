"""Keep raw preservation differences for the intentional single-object rebind."""
import sys,json
from pathlib import Path
F=Path(__file__).resolve();ROOT=Path('D:/CodexArtBackups/lord-attack-r18/flicker_r19')
m=json.loads((ROOT/'jacket_fix.json').read_text())
script=F.parents[3]/'reference_workflow/checks/compare_preservation.py'
sys.argv=[str(script),'--','--source',m['source'],'--candidate',m['candidate'],'--armature','Shared_Humanoid_CC0_Rig','--report',str(ROOT/'appearance_preservation.json')]
exec(compile(script.read_text(),str(script),'exec'),{'__file__':str(script),'__name__':'__main__'})
