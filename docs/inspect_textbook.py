from pathlib import Path
from urllib.request import urlopen
from urllib.parse import quote
import json, re
import fitz
import sys
sys.stdout.reconfigure(encoding='utf-8')

root = Path(__file__).parent / '教材核查'
root.mkdir(exist_ok=True)
paths = []
for subject, directory in [('语文', '小学/语文/统编版'), ('英语', '小学/英语/人教版（一年级起点）（主编：吴欣）')]:
    url = 'https://github.com/TapXWorld/ChinaTextbook/tree/master/' + quote(directory)
    try:
        html = urlopen(url, timeout=25).read().decode()
        found = list(dict.fromkeys(re.findall(r'"path":"([^"]+)"', html)))
        (root / (subject + '目录.json')).write_text(json.dumps(found, ensure_ascii=False, indent=2), encoding='utf-8')
        print(subject, json.dumps(found, ensure_ascii=False)[:7000])
        candidates = [p for p in found if p.startswith(directory + '/') and p.endswith('.pdf') and ('一年级' in p or '一年' in p) and '上' in p]
        if candidates:
            paths.append(candidates[0])
    except Exception as e:
        print(subject, str(e))
for path in paths:
    try:
        data = urlopen('https://raw.githubusercontent.com/TapXWorld/ChinaTextbook/master/' + quote(path), timeout=45).read()
        label = '语文' if '/语文/' in path else '英语'
        target = root / (label + '一年级上册-仓库参考.pdf')
        target.write_bytes(data)
        doc = fitz.open(target)
        text = '\n'.join(f'--- PDF第{i+1}页 ---\n' + doc[i].get_text() for i in range(min(18, len(doc))))
        (root / (label + '前18页提取.txt')).write_text(text, encoding='utf-8')
        print(label, path, len(data), 'bytes', len(doc), 'pages', text[:12500])
    except Exception as e:
        print('MATH', str(e))
