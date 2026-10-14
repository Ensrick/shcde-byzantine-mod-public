"""Original all-frame EEVEE package checks restricted to one declared view."""
from adapter import OLD,load

text=(OLD/'package_eevee.py').read_text().replace('PASS COMPLETE NEW GUARDED EEVEE REST PNG BANK','PASS COMPLETE NEW GUARDED EEVEE SCAN PNG BANK')
p=load('_scan_original_package',OLD/'package_eevee.py',text)
if __name__=='__main__':p.main()
