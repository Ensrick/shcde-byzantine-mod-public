"""G59 visual-only recovery; preserve the failed native process receipt verbatim."""
import hashlib
from pathlib import Path
from adapter import OLD, ROOT, c, completed, load

PROOF = ROOT.parent / 'terminal_race/OUTPUT_REVALIDATION_G59.json'
PROOF_SHA = 'c8de28e62a78c0658d140ca96c46153be23cfde64e9fecf8a42c08f10df67fa4'
FAILED_SHA = '5e376f8b743c5f03e9990a7694212090676857a4fc1830012e140ed4035da185'
WARNING = 'G59 wrapper REFUSED/INCOMPLETE; native exit UNKNOWN. Existing original outputs independently revalidated for offline visual review only; export forbidden.'


def verify_recovered_output(name, bank, spec, launch):
    c.require(name == 'slow_scan_rear_quarter_v1', 'Recovery is only for the explicit G59 rear bank')
    c.require(c.sha(PROOF) == PROOF_SHA, 'Immutable output-revalidation proof changed')
    proof = c.read(PROOF)
    failed = bank.parent / (bank.name + '_dispatch') / 'COMPLETED.json'
    c.require(c.sha(failed) == FAILED_SHA == proof['failed_wrapper_sha256'], 'Original failed receipt changed')
    c.require(Path(proof['failed_wrapper_receipt']).resolve() == failed.resolve(), 'Wrong failed process binding')
    c.require(launch['status'] == proof['failed_wrapper_status'] == 'REFUSED/INCOMPLETE'
              and launch['caller_exit_code'] == proof['failed_wrapper_caller_exit_code'] == 1
              and 'exit_code' not in launch, 'Do not reinterpret the failed/unknown native exit as clean')
    c.require(proof['status'] == 'COMPLETE original output independently revalidated for offline visual review only; original wrapper remains REFUSED'
              and proof['native_exit_code'].startswith('UNKNOWN;'), 'Wrong recovery scope')
    c.require(proof['source_scene_sha256'] == spec['scene']['sha256']
              and proof['freeze_sha256'] == c.sha(bank / 'FREEZE.json') == launch['freeze_sha256'], 'Wrong frozen source/spec')
    for path, digest in proof['preserved_failed_evidence'].items():
        c.require(c.sha(path) == digest, 'Original failed evidence changed')
    actual = completed(bank, spec, proof['freeze_sha256'], launch['resource_grant'])
    c.require(actual == proof['original_full_output_checks'], 'Original complete output guards no longer pass')
    c.require(actual['images'] == actual['source_phases'] == 144 and actual['views'] == 1
              and actual['complete_source_seconds'] == 4.75 and actual['export_allowed'] is False,
              'Recovery is not the complete requested visual bank')
    return {'scope': WARNING, 'proof': str(PROOF), 'proof_sha256': PROOF_SHA,
            'failed_wrapper': str(failed), 'failed_wrapper_sha256': FAILED_SHA,
            'failed_wrapper_status': launch['status'], 'native_exit_code': proof['native_exit_code'],
            'recovery_recipe_sha256': c.sha(Path(__file__)),
            'original_package_source_sha256': c.sha(OLD / 'package_eevee.py'),
            'transformed_package_source_sha256': TRANSFORMED_SHA, 'original_output_checks': actual,
            'export_allowed': False}


text = (OLD / 'package_eevee.py').read_text()
old = """    require(launch['status']=='PASS COMPLETE NEW GUARDED EEVEE REST PNG BANK; MOVIES/VISUAL REVIEW PENDING' and
            launch['caller_exit_code']==launch['exit_code']==0 and launch['freeze_sha256']==sha(bank/'FREEZE.json'),
            'Completed clean owned native capture required before packaging')"""
c.require(text.count(old) == 1, 'Exact original clean-process prerequisite not found')
text = text.replace(old, '    recovery_authority = verify_recovered_output(a.bank, bank, spec, launch)')
needle = "'package_recipe_sha256': sha(Path(__file__)), 'python': sys.version,"
c.require(text.count(needle) == 1, 'Original package intent location changed')
text = text.replace(needle, "'package_recipe_sha256': sha(Path(__file__)), 'recovery_authority': recovery_authority, 'python': sys.version,")
needle = "    if (outputs / 'MEDIA.json').exists():"
c.require(text.count(needle) == 1, 'Original final media receipt location changed')
text = text.replace(needle, "    verify_recovered_output(a.bank, bank, spec, launch)\n"
                          "    receipt.update(status='COMPLETE REVALIDATED VISUAL TRANSPORT; ORIGINAL WRAPPER FAILED / NATIVE EXIT UNKNOWN',\n"
                          "                   recovery_authority=recovery_authority, limitations=[*spec['limitations'], recovery_authority['scope']])\n"
                          + needle)
TRANSFORMED_SHA = hashlib.sha256(text.encode('utf-8')).hexdigest()
p = load('_scan_original_package_recovery', OLD / 'package_eevee.py', text)
p.verify_recovered_output = verify_recovered_output
if __name__ == '__main__':
    p.main()
