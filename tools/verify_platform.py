"""Integration and browser checks with isolated temporary learning records."""
import hashlib
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import sys
import tempfile
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import server
from playwright.sync_api import sync_playwright

class QuietHandler(server.Handler):
    def log_message(self, *args):
        pass

def run():
    report = []
    output = ROOT / 'test-results'
    output.mkdir(exist_ok=True)
    books = json.loads((ROOT / 'resources/catalog.json').read_text(encoding='utf-8'))['books']
    assert len(books) == 6
    for book in books:
        pdf = ROOT / book['file'].lstrip('/')
        assert hashlib.sha256(pdf.read_bytes()).hexdigest() == book['sha256']
        with server.pymupdf.open(pdf) as document:
            assert document.page_count == book['pages']
    report.append('6 full PDFs: checksum and page count verified')
    lessons = server.lesson_map()
    assert len(lessons) == 275
    assert len(lessons) == sum(len(u['lessons']) for s in server.curriculum() for u in s['units']), 'Duplicate lesson IDs'
    for lesson in lessons.values():
        assert len(lesson['questions']) >= 3
        assert all(0 <= q['answer'] < len(q['options']) for q in lesson['questions'])
        assert lesson['source']['pdfPage'] >= 1
        assert all(step.get('childText') for step in lesson['steps'])
        assert all(q.get('childPrompt') for q in lesson['questions'])
    coverage=server.coverage_data()
    assert len(coverage)==6
    for group in coverage:
        assert all(lid in lessons for item in group['items'] for lid in item['lessonIds'])
    sources=json.loads((ROOT/'resources/sources.json').read_text(encoding='utf-8'))['books']
    assert len(sources)==36 and len({b['id'] for b in sources})==36
    with tempfile.TemporaryDirectory() as legacy_temp:
        server.DB=Path(legacy_temp)/'old.db'
        with server.sqlite3.connect(server.DB,factory=server.ClosingConnection) as conn:
            conn.execute('CREATE TABLE attempts (id INTEGER PRIMARY KEY, lesson_id TEXT NOT NULL, mode TEXT NOT NULL, score INTEGER NOT NULL, total INTEGER NOT NULL, hints INTEGER NOT NULL, created_at TEXT NOT NULL, answers TEXT NOT NULL)')
            conn.execute('INSERT INTO attempts VALUES (1,?,?,?,?,?,?,?)',('math-count','check',3,3,0,'2020-01-01T00:00:00+00:00','[1,0,2]'))
            conn.execute('CREATE TABLE manual_records (lesson_id TEXT NOT NULL,task_id TEXT NOT NULL,status TEXT NOT NULL,note TEXT NOT NULL,checked TEXT NOT NULL,updated_at TEXT NOT NULL,PRIMARY KEY(lesson_id,task_id))')
            old_lesson=next(l for l in lessons.values() if l.get('manualTasks'))
            old_task=old_lesson['manualTasks'][0]
            conn.execute('INSERT INTO manual_records VALUES (?,?,?,?,?,?)',(old_lesson['id'],old_task['id'],'independent','旧版说明','[]','2020-01-01T00:00:00+00:00'))
        legacy=server.state()
        assert len(legacy['attempts'])==1 and not legacy['progress']['math-count']['independent']
        assert legacy['manual'][old_lesson['id']][old_task['id']]['stale']
        assert len(server.export_data()['attempts'])==1
        report.append('Old database migration preserves records; unversioned quiz evidence and changed manual criteria require fresh validation')
    with tempfile.TemporaryDirectory() as temp:
        server.DB = Path(temp) / 'learning.db'
        httpd = ThreadingHTTPServer(('127.0.0.1', 0), QuietHandler)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        base = f'http://127.0.0.1:{httpd.server_port}'
        def request(path, body=None, headers=None):
            data = json.dumps(body).encode() if body is not None else None
            req = Request(base+path, data=data, headers=headers or {'Content-Type':'application/json'})
            with urlopen(req) as response:
                return response.status, response.read(), response.headers
        try:
            assert json.loads(request('/api/health')[1])['app'] == 'zhiya'
            assert json.loads(request('/api/state')[1])['progress'] == {}
            assert len(json.loads(request('/api/sources')[1])['books'])==36
            assert len(json.loads(request('/api/coverage')[1]))==6
            status, body, headers = request(books[0]['file'], headers={'Range':'bytes=0-15'})
            assert status == 206 and len(body) == 16 and body.startswith(b'%PDF')
            assert headers['Content-Range'].startswith('bytes 0-15/')
            assert request('/api/pages/chinese-1a/11')[1].startswith(b'\xff\xd8')
            request('/api/bookmarks',{'bookId':'english-1a','page':11})
            assert json.loads(request('/api/state')[1])['reading']['english-1a']['page']==11
            for invalid in ['/api/pages/chinese-1a/9999','/../server.py','/resources/catalog.json']:
                try:
                    request(invalid)
                    raise AssertionError('Private/missing resource was returned')
                except HTTPError as error:
                    assert error.code == 404
            lesson = lessons['math-count']
            answers = [q['answer'] for q in lesson['questions']]
            payload = {'lessonId':lesson['id'],'answers':answers,'hints':1,'mode':'check'}
            response = json.loads(request('/api/attempts',payload)[1])
            assert not response['state']['progress'][lesson['id']]['independent']
            payload['hints'] = 0
            response = json.loads(request('/api/attempts',payload)[1])
            assert response['state']['progress'][lesson['id']]['independent']
            response = json.loads(request('/api/attempts',payload)[1])
            assert not response['state']['progress'][lesson['id']]['retained']
            with server.connection() as conn:
                conn.execute("UPDATE attempts SET created_at='2020-01-01T00:00:00+00:00' WHERE id=2")
            response = json.loads(request('/api/attempts',payload)[1])
            assert response['state']['progress'][lesson['id']]['retained']
            payload['answers'] = [-1] * len(answers)
            response = json.loads(request('/api/attempts',payload)[1])
            assert response['state']['progress'][lesson['id']]['status'] == '部分任务未测'
            payload['answers']=answers
            response=json.loads(request('/api/attempts',payload)[1])
            assert response['state']['progress'][lesson['id']]['independent']
            assert not response['state']['progress'][lesson['id']]['retained'],'A failed/untested intervening attempt must reset delayed-review baseline'
            for invalid in [{**payload,'answers':[99]*len(answers)},{**payload,'lessonId':'missing'}]:
                try:
                    request('/api/attempts',invalid)
                    raise AssertionError('Invalid submission was accepted')
                except HTTPError as error:
                    assert error.code == 400
            report.append('HTTP PDF ranges, page rendering, path boundaries, scoring, help, untested, delayed review, validation: passed')
            manual_lesson = next(l for l in lessons.values() if l.get('manualTasks'))
            task = manual_lesson['manualTasks'][0]
            manual_payload = {'lessonId':manual_lesson['id'], 'taskId':task['id'], 'status':'independent', 'note':'验收：实物操作观察', 'checked':[True]*len(task['criteria'])}
            request('/api/manual-records',manual_payload)
            record = json.loads(request('/api/state')[1])['manual'][manual_lesson['id']][task['id']]
            assert record['status']=='independent' and all(record['checked'])
            assert not record['stale']
            assert manual_lesson['id'] not in json.loads(request('/api/state')[1])['progress'], 'Manual observation must not imply quiz mastery'
            for invalid in [{**manual_payload,'checked':[False]*len(task['criteria'])}, {**manual_payload,'taskId':'missing'}, {**manual_payload,'checked':[]}]:
                try:
                    request('/api/manual-records',invalid)
                    raise AssertionError('Invalid manual observation was accepted')
                except HTTPError as error:
                    assert error.code==400
            assert json.loads(request('/api/export')[1])['manual'][manual_lesson['id']][task['id']]['note']==manual_payload['note']
            exported=json.loads(request('/api/export')[1])
            assert exported['manualHistory'][0]['task_snapshot']['criteria']==task['criteria']
            try:
                request('/api/manual-records',{**manual_payload,'taskRevision':'outdated'})
                raise AssertionError('Outdated manual criteria were accepted')
            except HTTPError as error:
                assert error.code==409
            report.append('Manual observations: criteria required for independence, persistence/export, invalid task rejection, separate from quiz mastery')
            assessment_lesson=lessons['math-count']
            opening={'lessonId':assessment_lesson['id'],'revision':assessment_lesson['revision'],'mode':'review'}
            first=json.loads(request('/api/assessments',opening)[1])
            assert first['formId']=='context-1' and first['firstSeen']
            resumed=json.loads(request('/api/assessments',{**opening,'resumeId':first['id']})[1])
            assert resumed==first, 'Reload must preserve questions and first-presentation state'
            submission={'lessonId':assessment_lesson['id'],'mode':'review','hints':0,'assessmentId':first['id'],'answers':[q['answer'] for q in first['questions']]}
            before=len(json.loads(request('/api/state')[1])['attempts'])
            result=json.loads(request('/api/attempts',submission)[1])
            assert result['score']==len(first['questions'])
            request('/api/attempts',submission)
            assert len(json.loads(request('/api/state')[1])['attempts'])==before+1, 'Submission retry must not duplicate evidence'
            second=json.loads(request('/api/assessments',opening)[1])
            assert second['formId']=='context-2' and second['firstSeen']
            third=json.loads(request('/api/assessments',opening)[1])
            assert third['formId']=='core' and not third['firstSeen'], 'Legacy core attempts already exposed this form'
            repeated=json.loads(request('/api/assessments',opening)[1])
            assert not repeated['firstSeen'], 'Opening without submitting still exposes a task'
            request('/api/drafts',{'lessonId':assessment_lesson['id'],'revision':assessment_lesson['revision'],'mode':'review','assessmentId':repeated['id'],'stage':'quiz','step':0,'hints':0,'answers':[None]*len(repeated['questions'])})
            request('/api/attempts',submission)
            assert json.loads(request('/api/state')[1])['drafts'][assessment_lesson['id']]['assessmentId']==repeated['id'], 'Retrying an older submission must preserve a newer draft'
            for invalid_path,invalid_body,code in [
                ('/api/attempts',{**submission,'answers':[-1]*len(first['questions'])},400),
                ('/api/attempts',{**submission,'lessonId':'math-pair'},400),
                ('/api/attempts',{**submission,'mode':'check'},400),
                ('/api/assessments',{**opening,'revision':'old'},409),
                ('/api/attempts',{**submission,'assessmentId':'missing'},400)]:
                try:
                    request(invalid_path,invalid_body)
                    raise AssertionError('Invalid assessment request was accepted')
                except HTTPError as error:
                    assert error.code==code
            progress=json.loads(request('/api/state')[1])['progress']['math-count']
            assert progress['newTaskPasses']==1
            exported=json.loads(request('/api/export')[1])
            assert next(a for a in exported['assessments'] if a['id']==first['id'])['questions']==first['questions']
            with server.connection() as conn:
                conn.execute('UPDATE assessments SET revision=? WHERE id=?',('outdated',second['id']))
            try:
                request('/api/attempts',{**submission,'assessmentId':second['id']})
                raise AssertionError('Outdated assessment was graded')
            except HTTPError as error:
                assert error.code==409
            report.append('Assessment forms: least-exposed alternatives, persisted resume, exposure on open, server scoring, replay-safe submission, revision/mode/lesson validation')
            with sync_playwright() as p:
                chrome = Path('C:/Program Files/Google/Chrome/Application/chrome.exe')
                browser = p.chromium.launch(executable_path=str(chrome) if chrome.exists() else None, headless=True)
                errors = []
                page = browser.new_page(viewport={'width':1440,'height':1000}, device_scale_factor=1)
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto(base)
                page.get_by_role('heading',name='今天，学会一点新知识').wait_for()
                page.screenshot(path=str(output/'desktop-home.png'), full_page=True)
                assert page.locator('a[href*="reader/"]').count()==0
                page.get_by_role('link',name='家长入口',exact=True).click()
                page.get_by_role('link',name='教材资源',exact=False).first.click()
                page.get_by_role('heading',name='教材书架',exact=True).wait_for()
                assert page.locator('.book').count() == 6
                page.get_by_role('button',name='英语',exact=True).click()
                assert page.locator('.book').count() == 2
                page.locator('.book').first.locator('.book-actions a').first.click()
                page.locator('#textbook-page').wait_for()
                page.wait_for_function('document.querySelector("#textbook-page").naturalWidth > 0')
                page.locator('#page-number').fill('11')
                page.get_by_role('button',name='跳转',exact=True).click()
                page.wait_for_url('**/#reader/english-1a/11')
                page.wait_for_function('document.querySelector("#textbook-page").naturalWidth > 0')
                page.screenshot(path=str(output/'textbook-reader.png'), full_page=True)
                # Complete an actual UI lesson, then verify persistence and parent observation.
                page.goto(base+'/#lesson/chinese-world-1')
                page.locator('#next').wait_for()
                assert page.locator('[src*="/api/pages/"],a[href*="reader/"]').count()==0
                assert page.get_by_text('教材定位与本课范围',exact=True).count()==0
                while page.get_by_role('button',name='开始独立验证',exact=True).count() == 0:
                    page.locator('#next').click()
                page.get_by_role('button',name='开始独立验证',exact=True).click()
                for question in lessons['chinese-world-1']['questions']:
                    page.locator(f'[data-answer="{question["answer"]}"]').click()
                    page.locator('#next').click()
                page.get_by_role('heading',name='这次独立完成了').wait_for()
                page.screenshot(path=str(output/'lesson-result.png'), full_page=True)
                page.get_by_role('link',name='记录生活观察',exact=True).click()
                form = page.locator('form[data-lesson="chinese-world-1"]')
                form.locator('textarea').fill('换成手写字卡，能独立找到人；天还需要观察。')
                form.locator('[name="transfer"]').check()
                form.get_by_role('button',name='保存观察').click()
                page.get_by_role('status').filter(has_text='观察已保存').wait_for()
                page.reload()
                page.locator('form[data-lesson="chinese-world-1"] textarea').wait_for()
                assert '手写字卡' in page.locator('form[data-lesson="chinese-world-1"] textarea').input_value()
                assert json.loads(request('/api/export')[1])['observations']['chinese-world-1']['transfer'] == 1
                for lesson_id in ['math-pair','english-greetings']:
                    page.goto(base+'/#lesson/'+lesson_id)
                    page.locator('#next').wait_for()
                    page.locator('#next').click()
                    assert page.locator('.learning-material').count()==1
                    assert page.locator('[src*="/api/pages/"],a[href*="reader/"]').count()==0
                    while page.get_by_role('button',name='开始独立验证',exact=True).count() == 0:
                        page.locator('#next').click()
                    page.get_by_role('button',name='开始独立验证',exact=True).click()
                    for question in lessons[lesson_id]['questions']:
                        page.locator(f'[data-answer="{question["answer"]}"]').click()
                        page.locator('#next').click()
                    page.get_by_role('heading',name='这次独立完成了').wait_for()
                page.goto(base+'/#review/chinese-nature-1')
                page.locator('#hint').wait_for()
                page.locator('#hint').click()
                for _ in lessons['chinese-nature-1']['reviewForms'][0]['questions']:
                    page.get_by_role('button',name='还没学过 / 暂不测',exact=True).click()
                    page.locator('#next').click()
                page.get_by_role('heading',name='有些留到下次再学').wait_for()
                partial = json.loads(request('/api/state')[1])['progress']['chinese-nature-1']
                assert partial['status'] == '部分任务未测' and not partial['independent']
                report.append('Browser: book filter, real page jump, full lesson submission, parent save/reload/export passed')
                report.append('Browser: Chinese/Math/English adapted lessons, help and untested submission; no raw textbook pages or links in child classroom')
                # Point-counting is a real input activity, not a screenshot.
                page.goto(base+'/#lesson/math-count')
                page.locator('#next').wait_for()
                page.locator('#next').click()
                for counter in page.locator('.counter').all():counter.click()
                page.get_by_text('最后数到3，一共有3个。',exact=True).wait_for()
                page.screenshot(path=str(output/'child-math-material.png'),full_page=True)
                # Resume both a teaching step and a selected quiz answer across reload.
                page.wait_for_function('document.querySelector("#draft-status").textContent.includes("已保存")')
                page.reload()
                page.locator('.counter').first.wait_for()
                assert '2 /' in page.locator('.teaching .eyebrow').inner_text()
                while page.get_by_role('button',name='开始独立验证',exact=True).count()==0:
                    page.locator('#next').click()
                page.get_by_role('button',name='开始独立验证',exact=True).click()
                page.locator('[data-answer="1"]').click()
                page.wait_for_function('document.querySelector("#draft-status").textContent.includes("已保存")')
                page.reload()
                page.locator('.option.selected').wait_for()
                assert page.locator('.option.selected').get_attribute('data-answer')=='1'
                page.screenshot(path=str(output/'child-math-class.png'),full_page=True)
                page.goto(base+'/#lesson/english-school-objects')
                page.locator('#next').wait_for()
                page.locator('#next').click()
                page.locator('.listen-target').click()
                page.locator('[data-word="book"]').click()
                page.get_by_text('找到了，book。这是练习，可以继续听下一件。',exact=True).wait_for()
                page.screenshot(path=str(output/'child-english-class.png'),full_page=True)
                page.goto(base+'/#coverage/english')
                page.get_by_role('heading',name='教材内容覆盖',exact=True).wait_for()
                english_groups=[g for g in coverage if g['subject']=='english']
                assert page.locator('.coverage-item').count()==sum(len(g['items']) for g in english_groups)
                assert page.get_by_text('待制作',exact=True).count()==sum(not item['lessonIds'] for g in english_groups for item in g['items'])
                page.goto(base+'/#resources')
                page.get_by_role('heading',name='添加后续教材',exact=True).wait_for()
                page.locator('#resource-grade').select_option('2')
                assert page.locator('.resource-book').count()==6
                page.get_by_role('button',name='英语',exact=True).click()
                assert page.locator('.resource-book').count()==2
                page.screenshot(path=str(output/'resource-manager.png'),full_page=True)
                # An actual parent can save an open task, reload it and export it.
                page.goto(base+'/#guide/'+manual_lesson['id'])
                form=page.locator('form.manual-observation').first
                form.wait_for()
                form.locator('[name="criterion"]').first.uncheck()
                form.locator('select').select_option('independent')
                form.get_by_role('button',name='保存本项观察').click()
                assert '全部标准' in form.locator('.manual-status').inner_text()
                for checkbox in form.locator('[name="criterion"]').all():checkbox.check()
                form.locator('textarea').fill('浏览器验收：孩子先自己操作，未示范，完成全部标准。')
                form.get_by_role('button',name='保存本项观察').click()
                form.locator('.manual-status').filter(has_text='已保存').wait_for()
                page.reload()
                form=page.locator('form.manual-observation').first
                assert form.locator('select').input_value()=='independent'
                assert '浏览器验收' in form.locator('textarea').input_value()
                page.screenshot(path=str(output/'parent-manual-observation.png'),full_page=True)
                # Open a genuinely new lower-book English lesson and inspect its pictures.
                page.goto(base+'/#lesson/english-b6-lesson1')
                page.locator('.vocabulary-card svg').first.wait_for()
                assert page.locator('.vocabulary-card svg').count()==6
                page.screenshot(path=str(output/'english-clothes-cards.png'),full_page=True)
                attempts_before_practice=len(json.loads(request('/api/state')[1])['attempts'])
                page.evaluate("() => {window.__heardWord=''; speechSynthesis.speak=utterance=>{window.__heardWord=utterance.text;};}")
                page.locator('#audio-practice').click()
                assert page.locator('.audio-choice').count()==3
                assert not page.locator('.audio-choice').first.inner_text().strip(), 'Listening choices should use pictures, not visible word labels'
                page.locator('.audio-choice').first.click()
                assert '先点播放' in page.locator('.material-feedback').inner_text()
                page.locator('#play-word').click()
                target_word=page.evaluate('window.__heardWord')
                target_item=next(item for item in lessons['english-b6-lesson1']['steps'][0]['material']['items'] if item['word']==target_word)
                page.get_by_role('button',name=target_item['meaning'],exact=True).click()
                assert '找到了' in page.locator('.material-feedback').inner_text()
                assert page.locator('.audio-choice:disabled').count()==3
                assert len(json.loads(request('/api/state')[1])['attempts'])==attempts_before_practice
                page.screenshot(path=str(output/'english-picture-listening.png'),full_page=True)
                page.locator('#show-cards').click()
                # A late submission response must not pull a parent back into class.
                page.goto(base+'/#lesson/math-one-five')
                page.locator('#next').wait_for()
                while not page.get_by_role('button',name='开始独立验证',exact=True).count():
                    page.locator('#next').click()
                page.get_by_role('button',name='开始独立验证',exact=True).click()
                page.evaluate("""() => {const nativeFetch=window.fetch;window.fetch=async(...args)=>{const response=await nativeFetch(...args);if(args[0]==='/api/attempts')await new Promise(resolve=>window.__releaseAttempt=resolve);return response;};}""")
                for question in lessons['math-one-five']['questions']:
                    page.locator(f'[data-answer="{question["answer"]}"]').click()
                    page.locator('#next').click()
                page.wait_for_function("typeof window.__releaseAttempt==='function'")
                page.get_by_role('link',name='家长入口',exact=True).click()
                page.get_by_role('heading',name='家长中心',exact=True).wait_for()
                page.evaluate('window.__releaseAttempt()')
                page.wait_for_function("location.hash==='#parent' && document.querySelector('.weekly-report')!==null")
                assert not page.locator('.classroom').count()
                vocabulary=list({item['word']:item for lesson in lessons.values() for step in lesson['steps'] if step.get('material',{}).get('type')=='vocabulary' for item in step['material']['items']}.values())
                missing=page.evaluate("""async items=>{const {wordPicture}=await import('/word-pictures.js');return items.filter(item=>!wordPicture(item.word)).map(item=>item.word)}""",vocabulary)
                assert not missing,('Vocabulary pictures missing',missing)
                picture_page=browser.new_page(viewport={'width':1200,'height':850})
                picture_page.goto(base)
                picture_page.evaluate("""async items=>{const {wordPicture}=await import('/word-pictures.js');document.querySelector('#app').innerHTML='<main style="padding:24px"><h1>Original English practice pictures</h1><div style="display:grid;grid-template-columns:repeat(6,1fr);gap:14px">'+items.map(item=>'<figure style="margin:0;padding:10px;border:1px solid #ddd;background:white">'+wordPicture(item.word)+'<figcaption>'+item.word+'</figcaption></figure>').join('')+'</div></main>'}""",vocabulary)
                picture_page.screenshot(path=str(output/'english-picture-review.png'),full_page=True)
                picture_page.close()
                report.append('Browser: parent criteria save/reload, English SVG cards and picture-only listening practice, weekly evidence report, late submit response preserves navigation; practice does not create assessment evidence')
                report.append(f'{len(lessons)} child-facing lessons, 36-source grade/subject filters, explicit textbook coverage gaps, live counting/listening activities, lesson draft reload passed')
                # Responsive emulation is not a substitute for physical iPad/Android testing.
                for name, width, height, touch in [('ipad-landscape',1180,820,True),('android-portrait',800,1280,True),('mobile-parent',390,844,True),('desktop',1440,1000,False)]:
                    context = browser.new_context(viewport={'width':width,'height':height},has_touch=touch)
                    view = context.new_page()
                    view.on('pageerror',lambda error:errors.append(str(error)))
                    for route in ['home','courses','books','parent','lesson/english-greetings','guide/english-b6-lesson1','coverage','resources']:
                        view.goto(base+'/#'+route)
                        view.locator('.main').wait_for()
                        if route.startswith('lesson/'):view.locator('#next').wait_for()
                        assert view.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), (name,route,'horizontal overflow')
                    view.goto(base+'/#home')
                    view.get_by_role('heading',name='今天，学会一点新知识').wait_for()
                    view.screenshot(path=str(output/(name+'.png')), full_page=True)
                    context.close()
                assert not errors, errors
                browser.close()
                report.append('Chromium responsive layouts: tablet landscape/portrait, phone parent, desktop; no page errors or horizontal overflow')
        finally:
            httpd.shutdown()
            httpd.server_close()
    (output/'verification.json').write_text(json.dumps({'checks':report,'limitations':['Chromium emulation only; real iPad Safari and Android Chrome remain to be tested','No original textbook audio or live child learning efficacy validation']},ensure_ascii=False,indent=2),encoding='utf-8')
    for entry in report:
        print('PASS:',entry)

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    run()
