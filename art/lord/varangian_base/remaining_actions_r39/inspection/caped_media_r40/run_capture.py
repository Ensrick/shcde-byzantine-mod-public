"""Root-granted original bounded single-view dispatcher; no import-time launch."""
import argparse
import sys
from adapter import OLD, OWN, c, load, completed


def main():
    p=argparse.ArgumentParser();p.add_argument('--bank',required=True)
    p.add_argument('--expected-freeze-sha256',required=True);p.add_argument('--resource-grant',required=True)
    a=p.parse_args()
    text=(OLD/'run_rest.py').read_text();old='PASS COMPLETE NEW GUARDED EEVEE REST PNG BANK'
    c.require(text.count(old)==1,'Original owned-completion status anchor changed')
    text=text.replace(old,'PASS COMPLETE NEW GUARDED EEVEE CAPED INSPECTION PNG BANK')
    runner=load('_r40_original_owned_capture',OLD/'run_rest.py',text)
    runner.OWN=OWN;runner.BANK=a.bank;runner.completed=completed
    sys.argv=[sys.argv[0],'--expected-freeze-sha256',a.expected_freeze_sha256,'--resource-grant',a.resource_grant]
    runner.main()


if __name__=='__main__':main()
