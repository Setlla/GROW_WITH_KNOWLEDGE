"""Check course/source integrity; this is not a substitute for teaching review."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import server

def run():
    courses=server.curriculum()
    catalog={b['id']:b for b in json.loads((ROOT/'resources/catalog.json').read_text(encoding='utf-8'))['books']}
    lessons={}
    question_ids=set()
    task_ids=set()
    summary=[]
    for course in courses:
        counts=Counter()
        for unit in course['units']:
            assert unit['bookId'] in catalog
            for lesson in unit['lessons']:
                lid=lesson['id']
                assert lid not in lessons, ('duplicate lesson',lid)
                lessons[lid]=lesson
                assert all(lesson.get(key) for key in ['goal','steps','questions','prerequisites','transfer','reviewPrompt'])
                src=lesson['source']
                assert src['bookId']==unit['bookId'],(lid,'wrong source book')
                book=catalog[src['bookId']]
                assert type(src['pdfPage']) is int and 1<=src['pdfPage']<=book['pages'],(lid,'source page out of bounds')
                printed=int(src['printedPage'])
                offset=4 if src['bookId']=='english-1b' else 5
                assert printed+offset==src['pdfPage'],(lid,'printed/PDF page offset')
                assert all(step.get('childText') and step.get('childTitle') for step in lesson['steps']),lid
                form_ids={'core'}
                forms=[dict(id='core',questions=lesson['questions'])]+lesson.get('reviewForms',[])
                for form in forms:
                    if form['id']!='core':
                        assert form['id'] not in form_ids,(lid,'duplicate review form')
                        form_ids.add(form['id'])
                    assert len(form['questions'])>=3
                    for q in form['questions']:
                        assert q['id'] not in question_ids,('duplicate question',q['id'])
                        question_ids.add(q['id'])
                        assert q.get('childPrompt') and q.get('explanation'),(lid,'missing prompt/feedback')
                        assert type(q['answer']) is int and 0<=q['answer']<len(q['options']),q['id']
                        assert len(set(q['options']))==len(q['options'])>=3,(q['id'],'ambiguous duplicate options')
                    counts['coreQuestions' if form['id']=='core' else 'alternativeQuestions']+=len(form['questions'])
                for task in lesson.get('manualTasks',[]):
                    assert task['id'] not in task_ids,('duplicate manual task',task['id'])
                    task_ids.add(task['id'])
                    assert task.get('title') and task.get('prompt') and len(task.get('criteria',[]))>=2
                    assert len(set(task['criteria']))==len(task['criteria'])
                counts['lessons']+=1
                counts['manualTasks']+=len(lesson.get('manualTasks',[]))
                counts['lessonsWithAlternativeForms']+=bool(lesson.get('reviewForms'))
        summary.append(dict(subject=course['subject'],**counts))
    mapped=set()
    for group in server.coverage_data():
        book=catalog[group['bookId']]
        assert all(1<=p<=book['pages'] for p in group['reviewedPdfPages'])
        item_ids=set()
        for item in group['items']:
            assert item['id'] not in item_ids
            item_ids.add(item['id'])
            assert 1<=item['pdfPage']<=book['pages']
            for lid in item['lessonIds']:
                assert lid in lessons and lessons[lid]['source']['bookId']==group['bookId'],(item['id'],lid)
                mapped.add(lid)
        if group['subject']=='chinese':
            assert not group['directoryVerification']['missingMainLessonEntries']
            for kind in ['recognition','writing']:
                schedule=group['characterSchedule'][kind]
                assert all(row['characters'] and row['lessonId'] in lessons for row in schedule)
    assert mapped==set(lessons),('unmapped lessons',sorted(set(lessons)-mapped))
    result=dict(subjects=summary,books=len(catalog),lessons=len(lessons),questions=len(question_ids),manualTasks=len(task_ids),
                checks=['Unique lesson/question/task IDs','All lessons mapped to source coverage','All source and reviewed pages within real PDF bounds','Printed/PDF offsets verified','Choices distinct, answer bounds, child text, feedback and manual criteria present','Chinese directory and character schedules linked'],
                limitations=['Structural/source integrity only; no claim of independent educational review or learning efficacy','Alternative forms currently cover the opening sequence, not all lessons','Original textbook recordings and real device/child trial remain external acceptance work'])
    output=ROOT/'test-results/curriculum-verification.json'
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    run()
