"""Explicit root-granted single-view capture; unchanged original resource policy."""
import argparse
import sys
from adapter import OLD,OWN,c,load,completed

def main():
    p=argparse.ArgumentParser();p.add_argument('--bank',required=True)
    p.add_argument('--expected-freeze-sha256',required=True);p.add_argument('--resource-grant',required=True)
    args=p.parse_args()
    text=(OLD/'run_rest.py').read_text().replace('PASS COMPLETE NEW GUARDED EEVEE REST PNG BANK','PASS COMPLETE NEW GUARDED EEVEE SCAN PNG BANK')
    runner=load('_scan_original_owned_runner',OLD/'run_rest.py',text)
    runner.OWN=OWN;runner.BANK=args.bank;runner.completed=completed
    sys.argv=[sys.argv[0],'--expected-freeze-sha256',args.expected_freeze_sha256,'--resource-grant',args.resource_grant]
    runner.main()

if __name__=='__main__':main()
