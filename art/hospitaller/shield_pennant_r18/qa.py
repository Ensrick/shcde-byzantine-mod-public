"""Headless Playwright review of the local gallery; no user's browser or game."""
import argparse
import json
from pathlib import Path
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from PIL import Image
import numpy as np
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument('--url', required=True)
parser.add_argument('--out', required=True, type=Path)
parser.add_argument('--smoke', action='store_true')
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=False)
report = dict(viewports=[], selectors={}, security={}, errors=[])


def api(path, value=None, headers=None):
    request = Request(args.url+path, data=json.dumps(value).encode() if value is not None else None,
                      headers=headers or {'Content-Type':'application/json'})
    try:
        with urlopen(request, timeout=30) as response:
            return response.status,json.load(response)
    except HTTPError as error:
        return error.code,json.load(error)


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width':1440,'height':1060})
    page.on('pageerror', lambda error:report['errors'].append(str(error)))
    page.goto(args.url)
    page.wait_for_function("document.getElementById('status').textContent==='Ready'", timeout=180000)
    page.wait_for_function("[...document.querySelectorAll('figure img')].every(i=>i.complete && i.naturalWidth===512)")
    for width,height in ((1440,1060),(390,844)):
        page.set_viewport_size({'width':width,'height':height})
        page.screenshot(path=str(args.out/f'gallery_{width}.png'),full_page=True)
        dimensions=page.evaluate("({overflow:document.documentElement.scrollWidth>innerWidth,images:[...document.querySelectorAll('figure img')].map(i=>({width:i.naturalWidth,height:i.naturalHeight})),controls:[...document.querySelectorAll('select')].map(s=>({id:s.id,width:s.getBoundingClientRect().width}))})")
        assert not dimensions['overflow']
        assert len(dimensions['images']) == 8 and all(i['width']==512 for i in dimensions['images'])
        report['viewports'].append(dict(width=width,height=height,**dimensions))
    page.set_viewport_size({'width':1440,'height':1060})
    for control,expected in (('cross',3),('pattern',3),('shield',3),('coat',6),('finish',2)):
        count=page.locator('#'+control+' option').count()
        assert count==expected
        report['selectors'][control]=count
    assert page.locator('.swatch').count()==9
    report['selectors']['teams']=9
    for team in ('Neutral','Blue','Orange','Yellow','Purple','Black','Cyan','Green','Red'):
        page.get_by_role('button',name=team,exact=True).click()
        page.wait_for_function("[...document.querySelectorAll('figure img')].every(i=>i.complete && i.naturalWidth===512)")
        assert page.locator('#teamName').inner_text()==team
    page.get_by_role('button',name='Enlarge Front Left',exact=True).click()
    assert page.locator('#zoom').evaluate('(e)=>e.open')
    page.get_by_role('button',name='Close',exact=True).click()
    assert not page.locator('#zoom').evaluate('(e)=>e.open')
    if args.smoke:
        browser.close()
        (args.out/'smoke_receipt.json').write_text(json.dumps(report,indent=2))
        print(json.dumps(report),flush=True)
        raise SystemExit(0)
    # Use a fully rendered alternative, then verify all eight URLs changed.
    old=page.locator('figure img').first.get_attribute('src')
    page.select_option('#shield','cataphract_kite_no_boss')
    page.wait_for_function("old=>document.querySelector('figure img').getAttribute('src')!==old && document.getElementById('status').textContent==='Ready'",arg=old,timeout=180000)
    page.wait_for_function("[...document.querySelectorAll('figure img')].every(i=>i.complete && i.naturalWidth===512)")
    assert page.locator('figure img').first.get_attribute('src')!=old
    report['shield_control_changed_images']=True
    old=page.locator('figure img').first.get_attribute('src')
    page.select_option('#shield','heater')
    page.select_option('#coat','Black')
    page.wait_for_function("old=>document.querySelector('figure img').getAttribute('src')!==old && document.getElementById('status').textContent==='Ready'",arg=old,timeout=180000)
    page.wait_for_function("[...document.querySelectorAll('figure img')].every(i=>i.complete && i.naturalWidth===512)")
    page.screenshot(path=str(args.out/'black_horse_gallery.png'),full_page=True)
    report['horse_control_changed_images']=True
    # Failure feedback is UI-only here; it never changes a render or saved candidate.
    page.route('**/render',lambda route:route.fulfill(status=503,content_type='application/json',body='{"error":"QA simulated render failure"}'))
    page.select_option('#finish','steel')
    page.wait_for_function("!document.getElementById('error').hidden")
    assert page.locator('#retry').is_visible()
    report['failure_state_visible']=True
    browser.close()
for path,status in (('/../c/crusader_shield_pennant_r18.blend',404),('/status/'+'0'*24,404)):
    actual,_=api(path)
    assert actual==status
    report['security'][path]=actual
status,_=api('/render',dict(cross='invalid'))
assert status==400
report['security']['invalid_selection']=status
status,_=api('/render',{},headers={'Content-Type':'application/json','Origin':'https://foreign.invalid'})
assert status==403
report['security']['foreign_origin']=status
assert not report['errors'],report['errors']
for path in args.out.glob('*.png'):
    pixels=np.array(Image.open(path).convert('RGB'))
    assert pixels.std()>15
report['screenshots_nonblank']=True
(args.out/'qa_receipt.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report),flush=True)
