"""Exercise resumable downloads and queue APIs using a local fixture, never external data."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import pymupdf

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.resource_library import ResourceLibrary, DownloadQueue, write_json
import server

def run():
    requests=[]
    document=pymupdf.open()
    for index in range(12):
        page=document.new_page()
        page.insert_text((45,50),f'Local test book - page {index+1}')
    pdf=document.tobytes()
    document.close()
    class SourceHandler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            header=self.headers.get('Range')
            requests.append((self.path,header))
            offset=int(header.removeprefix('bytes=').split('-')[0]) if header else 0
            ranged=bool(header) and self.path!='/ignore-range'
            if self.path=='/failure':
                self.send_error(503);return
            if ranged:
                self.send_response(206)
                self.send_header('Content-Range',f'bytes {offset}-{len(pdf)-1}/{len(pdf)}')
            else:
                self.send_response(200);offset=0
            self.send_header('Content-Length',str(len(pdf)-offset))
            self.end_headers()
            self.wfile.write(pdf[offset:])
    source_server=ThreadingHTTPServer(('127.0.0.1',0),SourceHandler)
    threading.Thread(target=source_server.serve_forever,daemon=True).start()
    class AppHandler(server.Handler):
        def log_message(self,*args):pass
    try:
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            library=ResourceLibrary(root)
            source={'id':'math-2a','subject':'math','subjectName':'数学','title':'Fixture · 二年级上册','grade':2,'term':'上','edition':'本地测试','sourcePath':'fixture.pdf','sourceUrl':f'http://127.0.0.1:{source_server.server_port}/file','repository':'local-test-only'}
            write_json(root/'resources/sources.json',{'books':[source]})
            partial=root/'resources/textbooks/math-2a.part'
            partial.parent.mkdir(parents=True)
            split=len(pdf)//2
            partial.write_bytes(pdf[:split])
            book=library.download('math-2a')
            assert requests[-1][1]==f'bytes={split}-'
            assert (root/'resources/textbooks/math-2a.pdf').read_bytes()==pdf
            assert book['pages']==12 and len(library.catalog())==1
            assert not partial.exists()
            request_count=len(requests)
            library.download('math-2a')
            assert len(requests)==request_count,'Existing valid file should not be re-downloaded'
            # A server ignoring Range must trigger a full overwrite, never append duplicates.
            (root/'resources/textbooks/math-2a.pdf').unlink()
            partial.write_bytes(pdf[:split])
            source['sourceUrl']=f'http://127.0.0.1:{source_server.server_port}/ignore-range'
            write_json(root/'resources/sources.json',{'books':[source]})
            library.download('math-2a')
            assert (root/'resources/textbooks/math-2a.pdf').read_bytes()==pdf
            catalog_before=(root/'resources/catalog.json').read_bytes()
            (root/'resources/textbooks/math-2a.pdf').write_bytes(pdf+b'changed')
            try:
                library.download('math-2a')
                raise AssertionError('Checksum change was accepted')
            except ValueError as error:
                assert '校验值' in str(error)
            assert (root/'resources/catalog.json').read_bytes()==catalog_before
            (root/'resources/textbooks/math-2a.pdf').write_bytes(pdf)
            # Queue and HTTP API: restricted IDs, actual persisted catalog, failed job, retry.
            source_b={**source,'id':'math-2b','term':'下','sourceUrl':f'http://127.0.0.1:{source_server.server_port}/failure'}
            write_json(root/'resources/sources.json',{'books':[source,source_b]})
            server.ROOT=root
            server.LIBRARY=library
            server.DOWNLOADS=DownloadQueue(library)
            app=ThreadingHTTPServer(('127.0.0.1',0),AppHandler)
            threading.Thread(target=app.serve_forever,daemon=True).start()
            base=f'http://127.0.0.1:{app.server_port}'
            def call(path,body=None):
                req=Request(base+path,data=json.dumps(body).encode() if body else None,headers={'Content-Type':'application/json'})
                with urlopen(req) as response:return response.status,json.loads(response.read())
            def wait_job(phase):
                deadline=time.monotonic()+10
                while time.monotonic()<deadline:
                    jobs=call('/api/downloads')[1]['jobs']
                    job=next((job for job in jobs if job['bookId']=='math-2b'),None)
                    if job and job['phase']==phase:return job
                    time.sleep(.03)
                raise AssertionError(f'Queue never reached {phase}')
            try:
                try:
                    call('/api/downloads',{'bookId':'../../outside'})
                    raise AssertionError('Unregistered resource accepted')
                except HTTPError as error:assert error.code==400
                assert call('/api/downloads',{'bookId':'math-2b'})[0]==202
                assert wait_job('failed')['error']
                assert len(library.catalog())==1
                source_b['sourceUrl']=f'http://127.0.0.1:{source_server.server_port}/file'
                write_json(root/'resources/sources.json',{'books':[source,source_b]})
                assert call('/api/downloads',{'bookId':'math-2b'})[0]==202
                wait_job('complete')
                assert len(call('/api/catalog')[1]['books'])==2
                assert all(book['downloaded'] for book in call('/api/sources')[1]['books'])
            finally:
                app.shutdown();app.server_close()
    finally:
        source_server.shutdown();source_server.server_close()
    report={'checks':['Partial PDF resumes from exact Range offset','HTTP 200 ignoring Range replaces instead of appending','Existing verified PDFs skip network','Checksum mismatch preserves catalog','Queue API rejects unknown IDs, reports failure, retries successfully, updates local catalog'],'source':'Isolated generated 12-page local PDF; no external downloads or family data changes'}
    write_json(ROOT/'test-results/resource-verification.json',report)
    for check in report['checks']:print('PASS:',check)

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    run()
