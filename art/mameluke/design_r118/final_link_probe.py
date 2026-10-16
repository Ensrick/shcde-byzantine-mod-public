"""Read back completed review pages/media over loopback; never queue renders."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin
from urllib.request import urlopen
import hashlib
import json

H = Path(__file__).parent
BASE = 'http://127.0.0.1:8780/'


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = set()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ['src', 'href'] and value:
                self.urls.add(value)


urls = set()
pages = ['/', '/clock/review.html', '/actions/review.html',
         '/clock/index.html', '/actions/index.html']
for path in pages:
    with urlopen(urljoin(BASE, path), timeout=30) as response:
        assert response.status == 200
        raw = response.read()
    parser = Links()
    parser.feed(raw.decode('utf-8'))
    for relative in parser.urls:
        absolute = urljoin(urljoin(BASE, path), relative)
        assert absolute.startswith(BASE), absolute
        urls.add(absolute)

catalog = json.loads(urlopen(BASE + 'api/catalog', timeout=30).read())
assert len(catalog) >= 24
for row in catalog:
    urls.update(urljoin(BASE, relative) for relative in row['images'])

results = []
for url in sorted(urls):
    with urlopen(url, timeout=30) as response:
        assert response.status == 200
        raw = response.read()
        assert len(raw) > 50
        results.append({'url': url, 'bytes': len(raw),
                        'sha256': hashlib.sha256(raw).hexdigest()})

result = {'complete': True, 'pages': pages, 'linked_files_read': len(results),
          'cache_sets': len(catalog), 'files': results,
          'render_requests_sent': 0, 'browser_or_UI_opened': False}
(H / 'final_link_probe.json').write_text(json.dumps(result, indent=2) + '\n')
print(f'All5 page routes and{len(results)} linked media/pages read back; no renders queued')
