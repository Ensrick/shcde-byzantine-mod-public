"""Make the real compiled scope gate reject controlled foreign corruption."""
import argparse, json, subprocess
from pathlib import Path

ap=argparse.ArgumentParser();ap.add_argument('--tool',type=Path,required=True)
ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--baseline',type=Path,required=True)
ap.add_argument('--donor',type=Path,required=True);ap.add_argument('--out',type=Path,required=True)
ap.add_argument('--game',type=Path,required=True);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=False)
records=[]
for kind in ('sentinel','identity_layout','reader','dependency'):
 bad=a.out/(kind+'.dll')
 command=['dotnet',str(a.tool),'corrupt',str(a.game),str(a.candidate),str(bad),kind]
 result=subprocess.run(command,capture_output=True,text=True);assert result.returncode==0,result.stderr
 result=subprocess.run(['dotnet',str(a.tool),'scope',str(a.game),str(a.baseline),str(bad),str(a.donor),str(a.out/(kind+'.json'))],capture_output=True,text=True)
 (a.out/(kind+'.log')).write_text(result.stdout+result.stderr,encoding='utf8')
 assert result.returncode!=0,(kind,'Actual scope gate accepted corruption')
 records.append({'case':kind,'rejected':True,'exit':result.returncode,'reason':(result.stdout+result.stderr).splitlines()[0]})
(a.out/'receipt.json').write_text(json.dumps({'passed':True,'cases':records,'scope':'Actual compiled preservation gate with four deliberately corrupted copies. Original candidate untouched; no installation.'},indent=2)+'\n')
print('Compiled scope gate rejected all four corruptions')
