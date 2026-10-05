"""Read-only saved scene comparison; keep final action outside source scene."""
from pathlib import Path
import sys,json
F=Path(__file__).resolve();ROOT=Path('D:/CodexArtBackups/lord-attack-r18/complete_diagonal')
m=json.loads((ROOT/'authoring_report.json').read_text())
script=F.parents[3]/'reference_workflow/checks/compare_preservation.py'
source=F.parents[1]/'overhead_r13/raised/Lord_R13_Overhead_Preparation.blend'
sys.argv=[str(script),'--','--source',str(source),'--candidate',m['candidate'],'--armature','Shared_Humanoid_CC0_Rig','--report',str(ROOT/'appearance_preservation.json')]
exec(compile(script.read_text(),str(script),'exec'),{'__file__':str(script),'__name__':'__main__'})
