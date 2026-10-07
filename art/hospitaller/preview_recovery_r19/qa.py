"""Preview recovery tests in isolated Chromium; never touch the user's tab."""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path
import time
from itertools import product
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import numpy as np
from PIL import Image
from playwright.async_api import async_playwright, Error as BrowserError


def api(url, path, selection=None):
    request = Request(url + path, data=json.dumps(selection).encode() if selection else None,
                      headers={'Content-Type': 'application/json'})
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


async def ready(page):
    await page.wait_for_function("document.getElementById('status').textContent==='Ready'", timeout=180000)
    await page.wait_for_function("[...document.querySelectorAll('figure img')].every(i=>i.complete&&i.naturalWidth===512)")


async def main(args):
    args.out.mkdir(parents=True, exist_ok=False)
    scene_before = digest(args.scene)
    report = {'checks': {}, 'errors': [], 'scene_sha256': scene_before}
    config = api(args.url, '/config')
    reported = dict(cross='templar', pattern='team_on_white', shield='kite', coat='Bay', finish='gold', ornaments=True)
    default = config['default']
    cached = {}
    for name, selection in (('reported', reported), ('default', default)):
        job = api(args.url, '/render', selection)['job']
        cached[name] = api(args.url, '/status/' + job)
        assert cached[name]['state'] == 'ready'
    report['reported_job'] = cached['reported']['job']

    def url(selection=default, team=1):
        values = dict(selection, ornaments=str(selection['ornaments']).lower(), team=team)
        return args.url + '/?' + urlencode(values)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)

        async def page_for(selection=default, team=1):
            page = await browser.new_page(viewport={'width': 1440, 'height': 1060})
            page.on('pageerror', lambda error: report['errors'].append(str(error)))
            await page.goto(url(selection, team))
            await ready(page)
            return page

        page = await page_for(reported)
        assert await page.locator('#shield').input_value() == 'kite'
        assert 'Kite' in await page.locator('#shown').inner_text()
        for width, height in ((1440, 1060), (390, 844)):
            await page.set_viewport_size({'width': width, 'height': height})
            assert not await page.evaluate('document.documentElement.scrollWidth>innerWidth')
            await page.screenshot(path=str(args.out / f'kite_{width}.png'), full_page=True)
        await page.get_by_role('button', name='Black', exact=True).click()
        await page.reload()
        await ready(page)
        assert await page.locator('#teamName').inner_text() == 'Black'
        assert await page.locator('#shield').input_value() == 'kite'
        assert all('/6_' in path for path in await page.locator('figure img').evaluate_all('(images)=>images.map(i=>i.getAttribute("src"))'))
        report['checks']['reported_kite_and_refresh'] = True
        await page.close()

        # Use browser-only routes to exercise slow work without editing the queue.
        page = await page_for()
        fake_job = 'f' * 24
        await page.route('**/render', lambda route: route.fulfill(json={'job': fake_job}))
        steps = [dict(state='queued', completed=0, total=24),
                 dict(state='rendering', completed=8, total=24),
                 dict(state='rendering', completed=24, total=24), cached['reported']]

        async def progress(route):
            await route.fulfill(json=steps.pop(0) if steps else cached['reported'])

        await page.route('**/status/' + fake_job, progress)
        await page.select_option('#shield', 'kite')
        await page.wait_for_function("document.getElementById('status').textContent.startsWith('Queued:')")
        assert await page.locator('#progress').is_visible()
        assert await page.get_by_role('button', name='Enlarge Front', exact=True).is_disabled()
        await page.wait_for_function("document.getElementById('progress').value===8")
        await page.wait_for_timeout(600)
        assert await page.locator('#elapsed').inner_text() != '0:00'
        await page.screenshot(path=str(args.out / 'rendering_progress.png'), full_page=True)
        await page.wait_for_function("document.getElementById('status').textContent.startsWith('Finishing colours')")
        await ready(page)
        assert not await page.locator('#progress').is_visible()
        assert await page.get_by_role('button', name='Enlarge Front', exact=True).is_enabled()
        report['checks']['slow_progress_and_image_completion'] = True
        await page.close()

        page = await page_for()
        posts = []
        first_started = asyncio.Event()

        async def stale_post(route):
            values = route.request.post_data_json
            posts.append(values)
            if len(posts) == 1:
                first_started.set()
                await asyncio.sleep(2)
                try:
                    await route.fulfill(status=503, json={'error': 'QA stale failure'})
                except BrowserError:
                    pass  # Aborted old fetches may already have disconnected.
            else:
                await route.fulfill(json={'job': fake_job})

        await page.route('**/render', stale_post)
        await page.route('**/status/' + fake_job, lambda route: route.fulfill(json=cached['default']))
        await page.select_option('#shield', 'kite')
        await asyncio.wait_for(first_started.wait(), 5)
        await page.select_option('#shield', 'heater')
        await ready(page)
        await page.wait_for_timeout(2400)
        assert await page.locator('#error').is_hidden()
        assert await page.locator('#status').inner_text() == 'Ready'
        assert 'Heater' in await page.locator('#shown').inner_text()
        assert len(posts) == 2
        report['checks']['stale_failure_does_not_override_latest'] = True
        await page.close()

        page = await page_for()
        posts = []

        async def count_post(route):
            posts.append(route.request.post_data_json)
            await route.fulfill(json={'job': fake_job})

        await page.route('**/render', count_post)
        await page.route('**/status/' + fake_job, lambda route: route.fulfill(json=cached['default']))
        await page.select_option('#finish', 'steel')
        await page.locator('#ornaments').uncheck()
        await ready(page)
        await page.wait_for_timeout(500)
        assert len(posts) == 1, posts
        assert posts[0]['finish'] == 'steel' and posts[0]['ornaments'] is False
        report['checks']['select_checkbox_share_debounce'] = True
        await page.close()

        page = await page_for()
        release = asyncio.Event()

        async def hang(route):
            await release.wait()
            try:
                await route.fulfill(json=cached['reported'])
            except BrowserError:
                pass

        await page.route('**/render', lambda route: route.fulfill(json={'job': fake_job}))
        await page.route('**/status/' + fake_job, hang)
        start = time.monotonic()
        await page.select_option('#shield', 'kite')
        await page.locator('#error').wait_for(state='visible', timeout=20000)
        elapsed = time.monotonic() - start
        assert 14 <= elapsed < 20, elapsed
        assert 'timed out' in await page.locator('#error').inner_text()
        assert await page.locator('#retry').is_visible()
        release.set()
        await page.unroute('**/status/' + fake_job)
        await page.route('**/status/' + fake_job, lambda route: route.fulfill(json=cached['reported']))
        await page.locator('#retry').click()
        await ready(page)
        report['checks']['hung_fetch_timeout_and_retry_seconds'] = round(elapsed, 2)
        await page.close()

        page = await browser.new_page()
        page.on('pageerror', lambda error: report['errors'].append(str(error)))
        broken = '**/renders/**/1_front.png'
        await page.route(broken, lambda route: route.fulfill(status=404, body='QA image failure'))
        await page.goto(url(reported))
        await page.locator('#error').wait_for(state='visible')
        assert 'image' in await page.locator('#error').inner_text()
        assert await page.locator('#status').inner_text() != 'Ready'
        await page.unroute(broken)
        await page.locator('#retry').click()
        await ready(page)
        report['checks']['image_failure_not_reported_ready_and_retry'] = True
        await page.close()

        # A genuine new composite: this exercises Blender, not mocked images.
        preferred = dict(cross='jerusalem', pattern='quartered', shield='kite', coat='Palomino', finish='steel', ornaments=False)
        candidates = [preferred] + [dict(cross=c, pattern=p, shield='kite', coat=h, finish=f, ornaments=o)
                                    for c, p, h, f, o in product(config['cross'], config['pattern'], config['coat'], config['finish'], (False, True))]
        selection = None
        for candidate in candidates:
            key = hashlib.sha256(json.dumps(dict(selection=candidate, identity=cached['default']['cache_identity']), sort_keys=True).encode()).hexdigest()[:24]
            try:
                api(args.url, '/status/' + key)
            except HTTPError as error:
                if error.code != 404:
                    raise
                selection = candidate
                break
        assert selection, 'All kite looks are cached; retain the earlier uncached-render receipt.'
        page = await page_for()
        start = time.monotonic()
        for field in ('cross', 'pattern', 'shield', 'coat', 'finish'):
            await page.select_option('#' + field, selection[field])
        await page.locator('#ornaments').set_checked(selection['ornaments'])
        await page.wait_for_function("document.getElementById('views').getAttribute('aria-busy')==='true'")
        saw_progress = False
        while time.monotonic() - start < 240:
            if await page.locator('#status').inner_text() == 'Ready':
                break
            assert await page.locator('#error').is_hidden(), await page.locator('#error').inner_text()
            if await page.locator('#progress').evaluate('(e)=>e.value') > 0:
                saw_progress = True
            await page.wait_for_timeout(1000)
        await ready(page)
        assert saw_progress
        assert 'Kite' in await page.locator('#shown').inner_text()
        job = api(args.url, '/render', selection)['job']
        state = api(args.url, '/status/' + job)
        assert state['state'] == 'ready' and state['selection'] == selection
        assert len(state['checks']) == 8 and all(c['alpha_equal'] and c['protected_pixels_exact'] and c['framing_margin_pixels'] >= 2 for c in state['checks'])
        await page.screenshot(path=str(args.out / 'uncached_kite.png'), full_page=True)
        report['checks']['real_uncached_kite'] = dict(job=job, selection=selection, elapsed_seconds=round(time.monotonic() - start, 2), views=8, paired_checks=8)
        await page.close()
        await browser.close()

    assert not report['errors'], report['errors']
    assert digest(args.scene) == scene_before
    report['checks']['scene_unchanged'] = True
    for path in args.out.glob('*.png'):
        assert np.array(Image.open(path).convert('RGB')).std() > 15, path
    report['checks']['screenshots_nonblank'] = True
    report['ui_sha256'] = digest(Path(__file__).parents[1] / 'shield_pennant_r18' / 'index.html')
    (args.out / 'qa_receipt.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', required=True)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--scene', required=True, type=Path)
    asyncio.run(main(parser.parse_args()))
