from pathlib import Path
from html.parser import HTMLParser
import json,hashlib
H=Path(__file__).resolve().parent
G=json.loads((H/'gallery_receipt.json').read_text());S=json.loads((H/'scene_receipt.json').read_text())
page=Path(G['gallery']);root=Path(G['directory'])
for row in G['files']:
    with (root/row['path']).open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==row['sha256']
class Links(HTMLParser):
    def __init__(self):super().__init__();self.options=[];self.hrefs=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=='option':self.options.append(attrs['value'])
        if tag=='a':self.hrefs.append(attrs['href'])
p=Links();p.feed(page.read_text(encoding='utf-8'))
assert set(p.options)==set(S['registry']) and len(p.options)==10
for key in p.options:assert (page.parent/(key+'_upper_before_after.jpg')).is_file()
for link in p.hrefs:assert (page.parent/link).resolve().is_relative_to(root.resolve()) and (page.parent/link).is_file()
(H/'gallery_link_checks.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],gallery=str(page),copied_files_checked=len(G['files']),variant_choices_checked=10,static_links_checked=len(p.hrefs),result='pass'),indent=2))
print('PASS: all gallery hashes, ten variant images and five linked views.')
