"""Single checked sequence for this gait bundle; every failure stops deployment."""
import argparse, subprocess, sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]

def run_sequence(commands,cwd):
 for command in commands:subprocess.run(command,cwd=cwd,check=True)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--game',type=Path,required=True)
 ap.add_argument('--install',action='store_true',help='Perform already-authorized installation after all prerequisites; otherwise dry-run only')
 a=ap.parse_args();root=a.candidate.resolve()
 gate=[sys.executable,'-X','utf8',str(H/'preinstall_gates.py'),'--candidate',str(root),'--game',str(a.game)]
 installer=[sys.executable,'-X','utf8',str(R/'tools/abi/install_abi_migration.py'),'--game',str(a.game),
  '--bundle',str(root/'install_bundle'),'--receipt-dir',str(root/'install_receipts')]
 commands=[gate,installer+['--dry-run']]
 if a.install:commands.append(installer)
 run_sequence(commands,R)

if __name__=='__main__':main()
