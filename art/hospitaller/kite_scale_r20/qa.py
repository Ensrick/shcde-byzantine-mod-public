"""Headless cached three-shield review, including round-label refresh retention."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument('--url', required=True)
parser.add_argument('--out', required=True, type=Path)
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=False)
report = dict(state='PROPOSED', errors=[], shields=[], teams=9, viewports=[])
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 1060})
    page.on('pageerror', lambda error: report['errors'].append(str(error)))
    page.goto(args.url + '/?review=R20')
    page.wait_for_function("document.getElementById('status').textContent==='Ready'", timeout=180000)
    for shield in ('heater', 'kite', 'cataphract_kite_no_boss'):
        if page.locator('#shield').input_value() != shield:
            old = page.locator('figure img').first.get_attribute('src')
            page.select_option('#shield', shield)
            page.wait_for_function("old=>document.querySelector('figure img').getAttribute('src')!==old&&document.getElementById('status').textContent==='Ready'", arg=old)
        page.wait_for_function("[...document.querySelectorAll('figure img')].every(i=>i.complete&&i.naturalWidth===512)")
        paths = page.locator('figure img').evaluate_all('(images)=>images.map(i=>i.getAttribute("src"))')
        assert len(paths) == 8 and len(set(paths)) == 8
        assert page.locator('header span').inner_text() == 'R20 \u00b7 Static Review'
        report['shields'].append(dict(shield=shield, images=paths))
        for width, height in ((1440, 1060), (390, 844)):
            page.set_viewport_size({'width': width, 'height': height})
            assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
            page.screenshot(path=str(args.out / f'{shield}_{width}.png'), full_page=True)
            report['viewports'].append(dict(shield=shield, width=width, height=height, overflow=False))
        page.set_viewport_size({'width': 1440, 'height': 1060})
    for colour in ('Neutral', 'Blue', 'Orange', 'Yellow', 'Purple', 'Black', 'Cyan', 'Green', 'Red'):
        page.get_by_role('button', name=colour, exact=True).click()
        page.wait_for_function("[...document.querySelectorAll('figure img')].every(i=>i.complete&&i.naturalWidth===512)")
        assert page.locator('#teamName').inner_text() == colour
    page.reload()
    page.wait_for_function("document.getElementById('status').textContent==='Ready'")
    assert page.locator('#shield').input_value() == 'cataphract_kite_no_boss'
    assert page.locator('header span').inner_text() == 'R20 \u00b7 Static Review'
    page.get_by_role('button', name='Enlarge Front Left', exact=True).click()
    assert page.locator('#zoom').evaluate('(e)=>e.open')
    page.get_by_role('button', name='Close', exact=True).click()
    assert not page.locator('#zoom').evaluate('(e)=>e.open')
    report['refresh_round_and_shield_preserved'] = True
    report['enlarge'] = True
    browser.close()
assert not report['errors'], report['errors']
(args.out / 'qa_receipt.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report), flush=True)
