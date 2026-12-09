"""Discover real PDF paths for the selected primary-school textbook series."""
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SERIES = {
    'chinese': ('语文', '统编版', '小学/语文/统编版'),
    'math': ('数学', '人教版', '小学/数学/人教版'),
    'english': ('英语', '人教版（一年级起点）', '小学/英语/人教版（一年级起点）（主编：吴欣）'),
}
NUMBERS = {word: index + 1 for index, word in enumerate('一二三四五六')}

def discover():
    sources = []
    for subject, (label, edition, directory) in SERIES.items():
        url = 'https://github.com/TapXWorld/ChinaTextbook/tree/master/' + quote(directory)
        with urlopen(Request(url, headers={'User-Agent': 'Zhiya/0.2'}), timeout=45) as response:
            html = response.read().decode('utf-8')
        paths = {json.loads('"' + raw + '"') for raw in re.findall(r'"path":"((?:\\.|[^"\\])*)"', html)}
        for path in sorted(paths):
            if not path.startswith(directory + '/') or not path.lower().endswith('.pdf'):
                continue
            match = re.search(r'([一二三四五六])年级([上下])册', path.rsplit('/', 1)[-1])
            if not match:
                continue
            grade, term = NUMBERS[match[1]], match[2]
            sources.append({'id': f'{subject}-{grade}{"a" if term == "上" else "b"}', 'subject': subject, 'subjectName': label, 'grade': grade, 'term': term, 'title': f'{label} · {match[1]}年级{term}册', 'edition': edition, 'sourcePath': path, 'sourceUrl': 'https://raw.githubusercontent.com/TapXWorld/ChinaTextbook/master/' + quote(path), 'repository': 'https://github.com/TapXWorld/ChinaTextbook'})
        print(f'Indexed {subject}: {sum(s["subject"] == subject for s in sources)} PDFs', flush=True)
    ids = [entry['id'] for entry in sources]
    if len(ids) != len(set(ids)):
        raise ValueError('Multiple source files for the same grade and term; manual selection required')
    sources.sort(key=lambda b: (b['grade'], list(SERIES).index(b['subject']), b['term'] == '下'))
    target = ROOT / 'resources' / 'sources.json'
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps({'scope': '小学语数英指定版本；发现真实目录文件，不等于已下载或版次核实', 'books': sources}, ensure_ascii=False, indent=2), encoding='utf-8')
    return sources

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    print(f'Total: {len(discover())} selectable resources')
