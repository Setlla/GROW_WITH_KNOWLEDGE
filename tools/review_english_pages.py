"""Render local source contact sheets for curriculum review, parent side only."""
import json
from pathlib import Path
import pymupdf
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]

def run():
    book = next(b for b in json.loads((ROOT/'resources/catalog.json').read_text(encoding='utf-8'))['books'] if b['id']=='english-1b')
    output = ROOT/'test-results/english-review'
    output.mkdir(exist_ok=True)
    with pymupdf.open(ROOT/book['file'].lstrip('/')) as doc:
        for k, start in enumerate(range(3, 67, 16)):
            sheet = Image.new('RGB', (1640, 2220), 'white')
            for n, page in enumerate(range(start, min(start+16, len(doc)))):
                pix = doc[page].get_pixmap(matrix=pymupdf.Matrix(0.85, 0.85))
                im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
                im.thumbnail((400, 525))
                x, y = (n%4)*410, (n//4)*555
                sheet.paste(im, (x,y+25))
                ImageDraw.Draw(sheet).text((x+8,y+5), f'PDF {page+1}', fill='black')
            sheet.save(output/f'sheet{k}.jpg')

if __name__=='__main__':
    run()
