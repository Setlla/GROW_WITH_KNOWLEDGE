"""Shared, resumable resource downloads for CLI and the local web application."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4
import pymupdf

ROOT = Path(__file__).resolve().parents[1]

def read_json(path, fallback):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else fallback

def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.' + uuid4().hex + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    temporary.replace(path)

class ResourceLibrary:
    def __init__(self, root=ROOT):
        self.root = Path(root)
        self.resources = self.root / 'resources'
        self.lock = threading.RLock()

    def sources(self):
        return read_json(self.resources / 'sources.json', {'books': []})['books']

    def catalog(self):
        return read_json(self.resources / 'catalog.json', {'books': []})['books']

    def source(self, book_id):
        source = next((book for book in self.sources() if book['id'] == book_id), None)
        if not source:
            raise ValueError('教材不在已登记资源目录中，请先更新目录')
        if not re.fullmatch(r'(chinese|math|english)-[1-6][ab]', book_id):
            raise ValueError('教材编号格式不正确')
        return source

    def download(self, book_id, progress=None):
        with self.lock:
            return self._download(book_id, progress or (lambda **value: None))

    def _download(self, book_id, progress):
        source = self.source(book_id)
        target = self.resources / 'textbooks' / f'{book_id}.pdf'
        target.parent.mkdir(parents=True, exist_ok=True)
        existing = next((book for book in self.catalog() if book['id'] == book_id), None)
        if not target.exists():
            partial = target.with_suffix('.part')
            old_reference = self.root / 'docs' / '教材核查' / f'{source["subjectName"]}一年级上册-仓库参考.pdf'
            if source['grade'] == 1 and source['term'] == '上' and old_reference.exists() and not partial.exists():
                shutil.copyfile(old_reference, partial)
            else:
                offset = partial.stat().st_size if partial.exists() else 0
                headers = {'User-Agent': 'Zhiya/0.2'}
                if offset:
                    headers['Range'] = f'bytes={offset}-'
                request = Request(source['sourceUrl'], headers=headers)
                try:
                    response = urlopen(request, timeout=90)
                except HTTPError as error:
                    if error.code != 416 or not offset:
                        raise
                    response = urlopen(Request(source['sourceUrl'], headers={'User-Agent':'Zhiya/0.2'}), timeout=90)
                with response:
                    append = response.status == 206 and offset > 0
                    if append:
                        match = re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)', response.headers.get('Content-Range', ''))
                        if not match or int(match[1]) != offset:
                            raise ValueError('下载续传位置与服务器响应不一致')
                        total = int(match[3])
                    else:
                        offset = 0
                        total = int(response.headers.get('Content-Length', 0))
                    received = offset
                    progress(phase='downloading', received=received, total=total)
                    with partial.open('ab' if append else 'wb') as file:
                        while block := response.read(1024 * 256):
                            file.write(block)
                            received += len(block)
                            progress(phase='downloading', received=received, total=total)
                    if total and received != total:
                        raise ValueError(f'文件未完整下载：{received}/{total}字节，重新下载将尝试续传')
            progress(phase='validating', received=partial.stat().st_size, total=partial.stat().st_size)
            with pymupdf.open(partial) as document:
                if document.page_count < 10:
                    raise ValueError('教材PDF页数异常')
            if existing and self.checksum(partial) != existing['sha256']:
                raise ValueError('新下载文件与原校验值不同，请核查来源版次后再替换')
            partial.replace(target)
        progress(phase='validating', received=target.stat().st_size, total=target.stat().st_size)
        checksum = self.checksum(target)
        if existing and checksum != existing['sha256']:
            raise ValueError('本地PDF与登记校验值不符，未覆盖原记录')
        with pymupdf.open(target) as document:
            page_count = document.page_count
            previews = self.resources / 'previews'
            previews.mkdir(exist_ok=True)
            document[0].get_pixmap(matrix=pymupdf.Matrix(.7, .7)).save(previews / f'{book_id}.jpg')
            excerpt = '\n'.join(document[i].get_text() for i in range(min(8,page_count)))
            extracted = self.resources / 'extracted'
            extracted.mkdir(exist_ok=True)
            (extracted / f'{book_id}.txt').write_text('\n'.join(f'--- PDF {i+1} ---\n{document[i].get_text()}' for i in range(page_count)), encoding='utf-8')
        book = {**source, 'pages':page_count, 'bytes':target.stat().st_size, 'sha256':checksum, 'file':f'/resources/textbooks/{book_id}.pdf', 'cover':f'/resources/previews/{book_id}.jpg', 'versionNote':'2022年8月第2版' if book_id=='math-1a' and '2022' in excerpt else '待核对当前适用版次', 'rights':'版权归原权利人；本地学习参考，未取得对外再发布授权', 'status':'verified'}
        books = {item['id']:item for item in self.catalog()}
        books[book_id] = book
        write_json(self.resources / 'catalog.json', {'books':list(books.values())})
        progress(phase='complete', received=book['bytes'], total=book['bytes'])
        return book

    @staticmethod
    def checksum(path):
        digest = hashlib.sha256()
        with path.open('rb') as file:
            while block := file.read(1024 * 1024):
                digest.update(block)
        return digest.hexdigest()

class DownloadQueue:
    def __init__(self, library=None):
        self.library = library or ResourceLibrary()
        self.jobs = {}
        self.lock = threading.Lock()

    def enqueue(self, book_id):
        self.library.source(book_id)
        with self.lock:
            current = self.jobs.get(book_id)
            if current and current['phase'] not in ['failed', 'complete']:
                return dict(current)
            job = {'bookId':book_id, 'phase':'queued', 'received':0, 'total':0, 'error':None}
            self.jobs[book_id] = job
        threading.Thread(target=self._run, args=(book_id,), daemon=True).start()
        return dict(job)

    def _run(self, book_id):
        def update(**fields):
            with self.lock:
                self.jobs[book_id].update(fields)
        try:
            self.library.download(book_id, update)
        except Exception as error:
            update(phase='failed', error=str(error))

    def snapshot(self):
        with self.lock:
            return [dict(job) for job in self.jobs.values()]
