"""Local family learning server. Run: python server.py"""
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import argparse
import hashlib
import json
import mimetypes
from pathlib import Path
import re
import sqlite3
import uuid
import pymupdf
from urllib.parse import unquote, urlparse
from tools.resource_library import ResourceLibrary, DownloadQueue

ROOT = Path(__file__).resolve().parent
VERSION = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()
DB = ROOT / 'data' / 'learning.db'
LIBRARY = ResourceLibrary(ROOT)
DOWNLOADS = DownloadQueue(LIBRARY)

class ClosingConnection(sqlite3.Connection):
    def __exit__(self, *args):
        try:
            return super().__exit__(*args)
        finally:
            self.close()

def connection():
    DB.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB, factory=ClosingConnection)
    conn.row_factory = sqlite3.Row
    conn.execute('CREATE TABLE IF NOT EXISTS attempts (id INTEGER PRIMARY KEY, lesson_id TEXT NOT NULL, mode TEXT NOT NULL, score INTEGER NOT NULL, total INTEGER NOT NULL, hints INTEGER NOT NULL, created_at TEXT NOT NULL, answers TEXT NOT NULL)')
    conn.execute('CREATE TABLE IF NOT EXISTS observations (lesson_id TEXT PRIMARY KEY, note TEXT NOT NULL, transfer INTEGER NOT NULL, updated_at TEXT NOT NULL)')
    conn.execute('CREATE TABLE IF NOT EXISTS reading (book_id TEXT PRIMARY KEY, page INTEGER NOT NULL, updated_at TEXT NOT NULL)')
    conn.execute('CREATE TABLE IF NOT EXISTS drafts (lesson_id TEXT PRIMARY KEY, body TEXT NOT NULL, updated_at TEXT NOT NULL)')
    conn.execute('CREATE TABLE IF NOT EXISTS manual_records (lesson_id TEXT NOT NULL, task_id TEXT NOT NULL, status TEXT NOT NULL, note TEXT NOT NULL, checked TEXT NOT NULL, updated_at TEXT NOT NULL, PRIMARY KEY(lesson_id,task_id))')
    columns = {row[1] for row in conn.execute('PRAGMA table_info(attempts)')}
    for name, definition in [('assessment_id','TEXT'),('revision',"TEXT NOT NULL DEFAULT ''"),('form_id',"TEXT NOT NULL DEFAULT 'core'"),('first_seen','INTEGER NOT NULL DEFAULT 0')]:
        if name not in columns:
            conn.execute(f'ALTER TABLE attempts ADD COLUMN {name} {definition}')
    conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS attempts_assessment ON attempts(assessment_id) WHERE assessment_id IS NOT NULL')
    conn.execute('CREATE TABLE IF NOT EXISTS assessments (id TEXT PRIMARY KEY, lesson_id TEXT NOT NULL, revision TEXT NOT NULL, mode TEXT NOT NULL, form_id TEXT NOT NULL, content_key TEXT NOT NULL, questions TEXT NOT NULL, first_seen INTEGER NOT NULL, created_at TEXT NOT NULL)')
    manual_columns={row[1] for row in conn.execute('PRAGMA table_info(manual_records)')}
    for name in ['task_revision','task_snapshot']:
        if name not in manual_columns:
            conn.execute(f"ALTER TABLE manual_records ADD COLUMN {name} TEXT NOT NULL DEFAULT ''")
    conn.execute('CREATE TABLE IF NOT EXISTS manual_events (id INTEGER PRIMARY KEY, lesson_id TEXT NOT NULL, task_id TEXT NOT NULL, status TEXT NOT NULL, note TEXT NOT NULL, checked TEXT NOT NULL, task_revision TEXT NOT NULL, task_snapshot TEXT NOT NULL, updated_at TEXT NOT NULL)')
    return conn

def curriculum():
    banks = {}
    for path in (ROOT/'content'/'assessments').glob('*.json'):
        banks.update(json.loads(path.read_text(encoding='utf-8')))
    data = [json.loads(p.read_text(encoding='utf-8')) for p in sorted((ROOT / 'content').glob('*.json'))]
    for subject in data:
        for unit in subject['units']:
            for lesson in unit['lessons']:
                lesson['reviewForms'] = banks.get(lesson['id'], [])
                for task in lesson.get('manualTasks',[]):
                    task['revision']=task_revision(task)
                lesson['revision'] = hashlib.sha256(json.dumps(lesson, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
    return data

def lesson_map():
    return {lesson['id']: lesson for subject in curriculum() for unit in subject['units'] for lesson in unit['lessons']}

def coverage_data():
    groups=[]
    for path in sorted((ROOT/'content'/'coverage').glob('*.json')):
        data=json.loads(path.read_text(encoding='utf-8'))
        for book in data.get('books',[data]):
            groups.append({**book,'subject':data['subject']})
    return groups

def task_revision(task):
    return hashlib.sha256(json.dumps({key:task[key] for key in ['title','prompt','criteria']},sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]

def state():
    current_lessons=lesson_map()
    with connection() as conn:
        attempts = [dict(row) for row in conn.execute('SELECT * FROM attempts ORDER BY id')]
        observations = {row['lesson_id']: dict(row) for row in conn.execute('SELECT * FROM observations')}
        reading = {row['book_id']: dict(row) for row in conn.execute('SELECT * FROM reading')}
        drafts = {row['lesson_id']: json.loads(row['body']) for row in conn.execute('SELECT * FROM drafts')}
        manual={}
        for row in conn.execute('SELECT * FROM manual_records'):
            record=dict(row)
            record['checked']=json.loads(record['checked'])
            task=next((t for t in current_lessons.get(row['lesson_id'],{}).get('manualTasks',[]) if t['id']==row['task_id']),None)
            record['stale']=task is None or record['task_revision']!=task_revision(task)
            manual.setdefault(row['lesson_id'],{})[row['task_id']]=record
    progress = {}
    for attempt in attempts:
        lid = attempt['lesson_id']
        entry = progress.setdefault(lid, {'attempts': 0, 'status': '学习中', 'independent': False, 'retained': False})
        entry['attempts'] += 1
        entry['lastScore'] = attempt['score']
        entry['total'] = attempt['total']
        entry['lastAt'] = attempt['created_at']
        if attempt['revision']!=current_lessons.get(lid,{}).get('revision'):
            entry['archivedAttempts']=entry.get('archivedAttempts',0)+1
            if not entry['independent']:
                entry['status']='旧版记录保留 · 待重新验证'
                entry['dueAt']=attempt['created_at']
            continue
        entry['newTaskChecks'] = entry.get('newTaskChecks',0) + int(bool(attempt['first_seen']))
        entry['newTaskPasses'] = entry.get('newTaskPasses',0) + int(bool(attempt['first_seen']) and attempt['score']==attempt['total'] and attempt['hints']==0 and attempt['mode']!='practice')
        entry['lastTaskEvidence'] = '首次呈现题组' if attempt['first_seen'] else '已见题组或旧版记录'
        if attempt['score'] == attempt['total'] and attempt['hints'] == 0 and attempt['mode'] != 'practice':
            if entry.get('firstIndependentAt') and datetime.fromisoformat(attempt['created_at']) - datetime.fromisoformat(entry['firstIndependentAt']) >= timedelta(hours=20):
                entry['retained'] = True
                entry['status'] = '跨日复测通过'
            if not entry.get('firstIndependentAt'):
                entry['firstIndependentAt'] = attempt['created_at']
            entry['independent'] = True
            if not entry['retained']:
                entry['status'] = '独立完成 · 待复测'
            entry['dueAt'] = (datetime.fromisoformat(attempt['created_at']) + timedelta(days=1 if not entry['retained'] else 3)).isoformat()
        else:
            chosen = json.loads(attempt['answers'])
            entry['status'] = '部分任务未测' if -1 in chosen else ('需要巩固' if attempt['hints'] == 0 else '提示后练习')
            entry['independent'] = False
            entry['retained'] = False
            entry.pop('firstIndependentAt',None)
            entry['dueAt'] = attempt['created_at']
    return {'progress': progress, 'observations': observations, 'attempts': attempts, 'reading':reading, 'drafts':drafts, 'manual':manual, 'storage': '本机服务端SQLite；同一服务地址共享一个家庭档案，当前无独立账号或公网访问控制'}

def export_data():
    result=state()
    with connection() as conn:
        result['assessments']=[{**dict(row),'questions':json.loads(row['questions'])} for row in conn.execute('SELECT * FROM assessments ORDER BY created_at,id')]
        result['manualHistory']=[{**dict(row),'checked':json.loads(row['checked']),'task_snapshot':json.loads(row['task_snapshot'])} for row in conn.execute('SELECT * FROM manual_events ORDER BY id')]
    result['exportVersion']=1
    result['exportedAt']=datetime.now(timezone.utc).isoformat()
    return result

class Handler(BaseHTTPRequestHandler):
    def json_response(self, value, status=200):
        body = json.dumps(value, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def do_GET(self):
        path = unquote(urlparse(self.path).path)
        if path == '/api/health':
            return self.json_response({'app': 'zhiya', 'version': VERSION, 'status': 'ok'})
        if path == '/api/catalog':
            catalog = ROOT / 'resources' / 'catalog.json'
            return self.json_response(json.loads(catalog.read_text(encoding='utf-8')) if catalog.exists() else {'books': []})
        if path == '/api/curriculum':
            return self.json_response(curriculum())
        if path == '/api/coverage':
            return self.json_response(coverage_data())
        if path == '/api/sources':
            local = {book['id']: book for book in LIBRARY.catalog()}
            return self.json_response({'books':[{**book,'downloaded':book['id'] in local} for book in LIBRARY.sources()]})
        if path == '/api/downloads':
            return self.json_response({'jobs':DOWNLOADS.snapshot()})
        if path in ('/api/state', '/api/export'):
            return self.json_response(export_data() if path=='/api/export' else state())
        page_match = re.fullmatch(r'/api/pages/([a-z]+-[1-6][ab])/(\d+)', path)
        if page_match:
            book_id, page_text = page_match.groups()
            catalog_file = ROOT / 'resources' / 'catalog.json'
            books = json.loads(catalog_file.read_text(encoding='utf-8'))['books'] if catalog_file.exists() else []
            book = next((b for b in books if b['id'] == book_id), None)
            page_number = int(page_text)
            if not book or not 1 <= page_number <= book['pages']:
                return self.json_response({'error': '教材页码不存在'}, 404)
            cache = ROOT / 'resources' / 'previews' / 'pages' / f'{book_id}-{page_number}-{book["sha256"][:10]}.jpg'
            if cache.exists():
                image_data = cache.read_bytes()
            else:
                with pymupdf.open(ROOT / 'resources' / 'textbooks' / f'{book_id}.pdf') as document:
                    image_data = document[page_number - 1].get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5)).tobytes('jpg')
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_bytes(image_data)
            self.send_response(200)
            self.send_header('Content-Type', 'image/jpeg')
            self.send_header('Content-Length', str(len(image_data)))
            self.send_header('Cache-Control', 'private, max-age=3600')
            self.end_headers()
            self.wfile.write(image_data)
            return
        if path.startswith('/api/'):
            return self.json_response({'error': '接口不存在'}, 404)
        if path.startswith('/resources/'):
            base = ROOT / 'resources'
            target = (ROOT / path.lstrip('/')).resolve()
            allowed = any(target.is_relative_to(base / folder) for folder in ['textbooks', 'previews'])
        else:
            base = ROOT / 'web'
            target = (base / ('index.html' if path == '/' else path.lstrip('/'))).resolve()
            allowed = target.is_relative_to(base)
        if not allowed or not target.is_file():
            return self.json_response({'error': '文件不存在'}, 404)
        size = target.stat().st_size
        start, end = 0, size - 1
        range_header = self.headers.get('Range')
        if range_header:
            match = re.fullmatch(r'bytes=(\d*)-(\d*)', range_header)
            if not match or not any(match.groups()):
                return self.json_response({'error': '不支持的Range'}, 416)
            a, b = match.groups()
            if a:
                start = int(a)
                end = min(int(b), size - 1) if b else size - 1
            else:
                start = max(0, size - int(b))
            if start >= size or start > end:
                self.send_response(416)
                self.send_header('Content-Range', f'bytes */{size}')
                self.end_headers()
                return
        self.send_response(206 if range_header else 200)
        self.send_header('Content-Type', mimetypes.guess_type(target.name)[0] or 'application/octet-stream')
        self.send_header('Content-Length', str(end - start + 1))
        self.send_header('Accept-Ranges', 'bytes')
        if target.suffix in ['.html','.js','.css']:
            self.send_header('Cache-Control','no-store')
        if range_header:
            self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        self.end_headers()
        try:
            with target.open('rb') as file:
                file.seek(start)
                remaining = end - start + 1
                while remaining:
                    block = file.read(min(1024 * 256, remaining))
                    if not block:
                        break
                    self.wfile.write(block)
                    remaining -= len(block)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def do_POST(self):
        try:
            origin = self.headers.get('Origin')
            if origin and urlparse(origin).netloc != self.headers.get('Host'):
                return self.json_response({'error': '不接受其他站点提交的学习记录'}, 403)
            if self.headers.get_content_type() != 'application/json':
                return self.json_response({'error': '请使用JSON提交'}, 415)
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 50000:
                raise ValueError('请求大小不正确')
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict):
                raise ValueError('请求必须是JSON对象')
            path = urlparse(self.path).path
            now = datetime.now(timezone.utc).isoformat()
            if path == '/api/downloads':
                if not isinstance(body.get('bookId'),str):
                    raise ValueError('请选择教材')
                return self.json_response(DOWNLOADS.enqueue(body['bookId']),202)
            if path == '/api/bookmarks':
                book = next((b for b in LIBRARY.catalog() if b['id'] == body.get('bookId')),None)
                page = body.get('page')
                if not book or type(page) is not int or not 1 <= page <= book['pages']:
                    raise ValueError('书签教材或页码不正确')
                with connection() as conn:
                    conn.execute('INSERT INTO reading VALUES (?,?,?) ON CONFLICT(book_id) DO UPDATE SET page=excluded.page,updated_at=excluded.updated_at',(book['id'],page,now))
                return self.json_response({'saved':True})
            lesson = lesson_map().get(body.get('lessonId'))
            if lesson is None:
                raise ValueError('课程不存在')
            if path == '/api/assessments':
                mode = body.get('mode')
                if mode not in ['check','review','practice']:
                    raise ValueError('测评模式不正确')
                if body.get('revision') != lesson['revision']:
                    return self.json_response({'error':'课程内容已更新，请刷新后再打开课程'},409)
                with connection() as conn:
                    conn.execute('BEGIN IMMEDIATE')
                    session = conn.execute('SELECT * FROM assessments WHERE id=?',(body.get('resumeId'),)).fetchone()
                    if session and (session['lesson_id']!=lesson['id'] or session['revision']!=lesson['revision'] or session['mode']!=mode):
                        raise ValueError('测评记录与当前课程不匹配')
                    if session and conn.execute('SELECT 1 FROM attempts WHERE assessment_id=?',(session['id'],)).fetchone():
                        session=None
                    if session is None:
                        forms = [{'id':'core','questions':lesson['questions']}]
                        if mode=='review':
                            forms=lesson.get('reviewForms',[])+forms
                        usage = {row['form_id']:row['n'] for row in conn.execute('SELECT form_id,COUNT(*) AS n FROM assessments WHERE lesson_id=? GROUP BY form_id',(lesson['id'],))}
                        form = min(forms,key=lambda form:usage.get(form['id'],0)) if mode=='review' else forms[0]
                        content_key = hashlib.sha256(json.dumps(form['questions'],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
                        seen=conn.execute('SELECT 1 FROM assessments WHERE content_key=?',(content_key,)).fetchone()
                        legacy= form['id']=='core' and conn.execute('SELECT 1 FROM attempts WHERE lesson_id=? AND form_id=?',(lesson['id'],'core')).fetchone()
                        session_id=uuid.uuid4().hex
                        conn.execute('INSERT INTO assessments VALUES (?,?,?,?,?,?,?,?,?)',(session_id,lesson['id'],lesson['revision'],mode,form['id'],content_key,json.dumps(form['questions'],ensure_ascii=False),int(not seen and not legacy),now))
                        session=conn.execute('SELECT * FROM assessments WHERE id=?',(session_id,)).fetchone()
                return self.json_response({'id':session['id'],'formId':session['form_id'],'firstSeen':bool(session['first_seen']),'questions':json.loads(session['questions'])})
            session=None
            if body.get('assessmentId'):
                with connection() as conn:
                    session=conn.execute('SELECT * FROM assessments WHERE id=?',(body['assessmentId'],)).fetchone()
                if session is None or session['lesson_id']!=lesson['id'] or session['mode']!=body.get('mode'):
                    raise ValueError('测评记录不存在或模式不匹配')
                if session['revision']!=lesson['revision']:
                    return self.json_response({'error':'课程内容已更新，请重新打开课程'},409)
            questions=json.loads(session['questions']) if session else lesson['questions']
            if path == '/api/drafts':
                if body.get('revision') != lesson['revision']:
                    return self.json_response({'error':'课程内容已更新，请重新打开课程'},409)
                draft_stage = body.get('stage')
                draft_step = body.get('step')
                draft_answers = body.get('answers')
                if draft_stage not in ['teach','quiz','task'] or type(draft_step) is not int:
                    raise ValueError('课堂草稿位置不正确')
                stage_items={'teach':lesson['steps'],'quiz':questions,'task':lesson.get('manualTasks',[])}
                if not 0 <= draft_step < len(stage_items[draft_stage]):
                    raise ValueError('课堂草稿步骤超出范围')
                if type(body.get('hints')) is not int or not 0 <= body['hints'] <= 10000 or body.get('mode') not in ['check','review','practice']:
                    raise ValueError('课堂草稿模式或提示不正确')
                if not isinstance(draft_answers,list) or len(draft_answers)!=len(questions):
                    raise ValueError('课堂草稿题目数量不正确')
                for answer,question in zip(draft_answers,questions):
                    if answer is not None and (type(answer) is not int or not -1 <= answer < len(question['options'])):
                        raise ValueError('课堂草稿选项不正确')
                draft = {key:body[key] for key in ['lessonId','revision','stage','step','answers','hints','mode']}
                if session:
                    draft['assessmentId']=session['id']
                with connection() as conn:
                    conn.execute('INSERT INTO drafts VALUES (?,?,?) ON CONFLICT(lesson_id) DO UPDATE SET body=excluded.body,updated_at=excluded.updated_at',(lesson['id'],json.dumps(draft),now))
                return self.json_response({'saved':True})
            if path == '/api/manual-records':
                task=next((task for task in lesson.get('manualTasks',[]) if task['id']==body.get('taskId')),None)
                status=body.get('status')
                note=body.get('note','')
                checked=body.get('checked')
                if task is None or status not in ['not-observed','supported','independent','review-needed']:
                    raise ValueError('人工任务或观察状态不正确')
                if body.get('taskRevision') is not None and body['taskRevision']!=task['revision']:
                    return self.json_response({'error':'观察标准已更新，请刷新后重新观察'},409)
                if not isinstance(note,str) or len(note)>2000 or not isinstance(checked,list) or len(checked)!=len(task['criteria']) or any(type(value) is not bool for value in checked):
                    raise ValueError('观察标准或说明格式不正确')
                if status=='independent' and not all(checked):
                    raise ValueError('标为独立完成前，请逐项确认观察标准；尚未满足可记录需要帮助或待复测')
                with connection() as conn:
                    values=(lesson['id'],task['id'],status,note,json.dumps(checked),now,task_revision(task),json.dumps(task,ensure_ascii=False))
                    conn.execute('INSERT INTO manual_records (lesson_id,task_id,status,note,checked,updated_at,task_revision,task_snapshot) VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(lesson_id,task_id) DO UPDATE SET status=excluded.status,note=excluded.note,checked=excluded.checked,updated_at=excluded.updated_at,task_revision=excluded.task_revision,task_snapshot=excluded.task_snapshot',values)
                    conn.execute('INSERT INTO manual_events (lesson_id,task_id,status,note,checked,updated_at,task_revision,task_snapshot) VALUES (?,?,?,?,?,?,?,?)',values)
                return self.json_response({'saved':True})
            if path == '/api/attempts':
                answers = body.get('answers')
                mode = body.get('mode')
                hints = body.get('hints', 0)
                if mode not in ['practice', 'check', 'review'] or type(hints) is not int or not 0 <= hints <= 10000:
                    raise ValueError('练习模式或提示记录不正确')
                if not isinstance(answers, list) or len(answers) != len(questions):
                    raise ValueError('请完成全部题目')
                for answer, question in zip(answers, questions):
                    if type(answer) is not int or not -1 <= answer < len(question['options']):
                        raise ValueError('答案选项不正确')
                score = sum(a == q['answer'] for a, q in zip(answers, questions))
                with connection() as conn:
                    conn.execute('BEGIN IMMEDIATE')
                    existing=conn.execute('SELECT * FROM attempts WHERE assessment_id=?',(session['id'],)).fetchone() if session else None
                    if existing and (json.loads(existing['answers'])!=answers or existing['hints']!=hints):
                        raise ValueError('本次测评已提交，请重新开始，不能覆盖旧答案')
                    if existing:
                        score=existing['score']
                    else:
                        conn.execute('INSERT INTO attempts (lesson_id,mode,score,total,hints,created_at,answers,assessment_id,revision,form_id,first_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?)', (lesson['id'], mode, score, len(answers), hints, now, json.dumps(answers),session['id'] if session else None,lesson['revision'],session['form_id'] if session else 'core',session['first_seen'] if session else 0))
                    draft=conn.execute('SELECT body FROM drafts WHERE lesson_id=?',(lesson['id'],)).fetchone()
                    if draft and (not session or json.loads(draft['body']).get('assessmentId')==session['id']):
                        conn.execute('DELETE FROM drafts WHERE lesson_id=?',(lesson['id'],))
                return self.json_response({'score': score, 'total': len(answers), 'state': state()})
            if path == '/api/observations':
                note = body.get('note', '')
                transfer = body.get('transfer', False)
                if not isinstance(note, str) or len(note) > 2000 or type(transfer) is not bool:
                    raise ValueError('观察记录格式不正确')
                with connection() as conn:
                    conn.execute('INSERT INTO observations VALUES (?,?,?,?) ON CONFLICT(lesson_id) DO UPDATE SET note=excluded.note,transfer=excluded.transfer,updated_at=excluded.updated_at', (lesson['id'], note, int(transfer), now))
                return self.json_response({'saved': True})
            return self.json_response({'error': '接口不存在'}, 404)
        except (ValueError, TypeError, json.JSONDecodeError, AttributeError) as error:
            self.json_response({'error': str(error)}, 400)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8000)
    args = parser.parse_args()
    connection().close()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f'Learning platform: http://{args.host}:{args.port}', flush=True)
    server.serve_forever()
