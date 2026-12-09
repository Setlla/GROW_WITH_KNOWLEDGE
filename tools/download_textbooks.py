"""Download selected textbook resources; re-runs validate or resume existing files."""
import argparse
import sys
from resource_library import ResourceLibrary, write_json

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--subjects', nargs='+', choices=['chinese','math','english'], default=['chinese','math','english'])
    parser.add_argument('--grades', nargs='+', type=int, choices=range(1,7), default=[1])
    parser.add_argument('--terms', nargs='+', choices=['上','下'], default=['上','下'])
    args = parser.parse_args()
    library = ResourceLibrary()
    if not library.sources():
        from index_textbooks import discover
        discover()
    selected = [book for book in library.sources() if book['subject'] in args.subjects and book['grade'] in args.grades and book['term'] in args.terms]
    if not selected:
        parser.error('No matching resources in the discovered source catalog')
    failures = []
    for source in selected:
        try:
            print(f'Preparing {source["id"]}: {source["title"]}', flush=True)
            book = library.download(source['id'])
            print(f'OK {book["id"]}: {book["pages"]} pages, {book["sha256"][:12]}', flush=True)
        except Exception as error:
            failures.append({'id':source['id'],'url':source['sourceUrl'],'error':str(error)})
            print(f'FAILED {source["id"]}: {error}', flush=True)
    write_json(library.resources / 'download-report.json', {'failures':failures,'verifiedBooks':len(library.catalog())})
    return bool(failures)

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    raise SystemExit(main())
