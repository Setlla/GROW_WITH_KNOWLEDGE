"""Read-only browser smoke check of the running family server."""
from pathlib import Path
import json
import sys
from urllib.request import urlopen
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
sys.stdout.reconfigure(encoding='utf-8')
BASE='http://127.0.0.1:8765'
with urlopen(BASE+'/api/health') as response:
    health=json.load(response)
assert health['version']==(ROOT/'VERSION').read_text(encoding='utf-8').strip(), 'Restart the server to load the current version'
with urlopen(BASE+'/api/curriculum') as response:
    curriculum=json.load(response)
lessons={l['id']:l for s in curriculum for u in s['units'] for l in u['lessons']}

def read_only_api(route):
    request=route.request
    if request.method=='GET':
        return route.continue_()
    if request.url.endswith('/api/assessments'):
        lesson=lessons[request.post_data_json['lessonId']]
        return route.fulfill(json={'id':'read-only-live-check','formId':'core','firstSeen':False,'questions':lesson['questions']})
    if request.url.endswith('/api/drafts'):
        return route.fulfill(json={'saved':True})
    route.abort()

with sync_playwright() as p:
    chrome=Path('C:/Program Files/Google/Chrome/Application/chrome.exe')
    browser=p.chromium.launch(executable_path=str(chrome) if chrome.exists() else None,headless=True)
    page=browser.new_page(viewport={'width':1180,'height':820},has_touch=True)
    page.route('**/api/**',read_only_api)
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    for route in ['home','lesson/math-count','lesson/english-school-objects','lesson/english-b6-lesson1','courses/chinese','parent','guide/english-b6-lesson1','coverage/english']:
        page.goto(BASE+'/#'+route)
        page.locator('.main').wait_for()
        assert page.locator('.error').count()==0
        if route.startswith('lesson/'):
            page.locator('#next').wait_for()
            assert page.locator('[src*="/api/pages/"],a[href*="reader/"]').count()==0
            page.screenshot(path=str(ROOT/'test-results'/('live-'+route.split('/')[1]+'.png')),full_page=True)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    assert not errors,errors
    browser.close()
print('PASS: current server version, live home/classrooms/courses/parent/manual guide/coverage; all browser writes intercepted, no family records changed')
