"""Build original companion lessons from the locally reviewed Year 1 textbooks.

Source review: English 1a PDF text pages 6–67; English 1b scanned PDF pages
5–66 visually reviewed in four contact sheets. No original audio
or complete textbook lyrics are reproduced. Existing lesson/question ids survive.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / 'content' / 'english.json'
DATA = json.loads(PATH.read_text(encoding='utf-8-sig'))
# Rebuilding must remain idempotent, including after later runs of this script.
OLD_UNITS = {u['id']: u for u in DATA['units']}
OLD = {l['id']: l for u in DATA['units'] for l in u['lessons']}
UNITS, COVER = [], {'english-1a': [], 'english-1b': []}
NOTE = '原创配套样例；中文、文字或图示支架题不代表独立听力或口语掌握。'
AUDIO_GAP = '原教材录音、原歌曲旋律与原演唱未接入；浏览器合成语音和原创拍节奏练习均不等于原录音。'


def source(book, page):
    return {'bookId': book, 'pdfPage': page + (5 if book == 'english-1a' else 4), 'printedPage': str(page)}


def question(i, row):
    # row: child prompt, spoken text, options (correct first), explanation.
    prompt, spoken, opts, explanation = row
    answer = i % len(opts)
    rotated = opts[-answer:] + opts[:-answer] if answer else opts[:]
    return {'id': '', 'prompt': prompt, 'childPrompt': prompt, 'spoken': spoken,
            'options': rotated, 'answer': answer,
            'explanation': explanation + ' 本题有图文/中文支架，独立听说另由家长观察。'}


def manual(i, title, prompt, criteria):
    children={
      '听词找意义':'听身边的大人说一个英语词，找一找对应的物品，再换一个试试。',
      '轮到你来回应':'请你和身边的大人轮流问答。先听清楚，再按自己的想法回答。',
      '换情境试一试':'换一个物品或位置，用刚才学过的话再试一试。',
      '把发生的事讲给我听':'请你讲讲刚才的故事：谁做了什么，后来发生什么？可以用自己的话和动作。',
      '不看答案来一次':'先不看示范，听一听，自己做一次；遇到困难可以说出来。',
      '换材料综合观察':'换一套小物品，请大人问一问，你自己来听、找、说。',
      '找生活里的字母':'看看这组字母，找出相同的，再在生活标识里找一找。',
      '听懂以后自己来':'请身边的大人出一个刚才学过的小任务，你先自己试一试。',
    }
    child_prompt=children.get(title,'和身边的大人一起，慢慢拍一拍，说一个词或一句话；再轮到你接着说。')
    return {'id': i, 'title': title, 'prompt': prompt, 'childPrompt':child_prompt, 'criteria': criteria}


def child_text(text):
    for parent_note in ['这是本平台原创语言节奏活动，不是教材原chant或原录音。',
                        '不使用、不仿称教材原旋律或原演唱。',
                        '本课奖励用于鼓励参与，不能替代证据；教材贴纸的实物粘贴未数字化。',
                        '字母名、字形和拼读能力分别看。']:
        text=text.replace(parent_note,'')
    return text.strip()


def build_lesson(i, title, intro, book, page, steps, rows, transfer, review,
                 vocabulary=None, tasks=None):
    lesson = {
        'id': i, 'title': title, 'childTitle': title, 'childIntro': intro,
        'goal': intro + ' ' + NOTE,
        'source': source(book, page), 'duration': 8,
        'prerequisites': ['按实际理解水平进入，已会可短测后前进，不以中班年龄限制进阶',
                          '不要求先识字；中文说明可由成人读出，示范与独立任务分开'],
        'steps': [{'title': '听清楚，想一想' if n == 0 else ('自己试试看' if n == 1 else '换一个再试'),
                   'childTitle': '听清楚，想一想' if n == 0 else ('自己试试看' if n == 1 else '换一个再试'),
                   'text': text, 'childText': child_text(text)} for n, text in enumerate(steps)],
        'questions': [], 'transfer': transfer,
        'reviewPrompt': review,
        'manualTasks': tasks or [],
    }
    if vocabulary:
        lesson['steps'][0]['material'] = {'type': 'vocabulary', 'items': [
            {'word': word, 'meaning': meaning} for word, meaning in vocabulary]}
    for n, row in enumerate(rows):
        q = question(n, row)
        q['id'] = i + '-q' + str(n + 1)
        lesson['questions'].append(q)
    return lesson


def coverage(book, i, title, pages, kind, targets, lessonids, note=''):
    first, last = pages if isinstance(pages, tuple) else (pages, pages)
    COVER[book].append({'id': i, 'title': title, 'printedPages': str(first) if first == last else f'{first}—{last}',
                        'pdfPage': source(book, first)['pdfPage'], 'kind': kind,
                        'targets': targets, 'lessonIds': lessonids,
                        'status': 'sample-ready' if lessonids else 'planned',
                        'note': note or NOTE})


def vocab_rows(words):
    rows = []
    for n, (word, meaning) in enumerate(words[:3]):
        distractors = [m for w, m in words if w != word and m != meaning][:2]
        rows.append((f'{word} 是哪一个？', word, [meaning] + distractors,
                     f'{word} 对应{meaning}；换样式后仍应能辨认，不只记字卡位置。'))
    return rows


def unit(book, no, name, start, words, l2, l3, story, rhythm, song, letters=None):
    """Each tuple carries topic-specific teaching and questions, not title-only shells."""
    key = ('a' if book.endswith('1a') else 'b') + str(no)
    prefix = 'english-' + key
    lo = start + 2
    unitid = prefix + '-unit'
    lessons = []
    wordtext = '；'.join(f'{w} 是{m}' for w, m in words)
    targets = [w for w, _ in words]
    l1 = build_lesson(prefix+'-lesson1', name+'：词语与听辨',
                     '认识'+ '、'.join(m for _, m in words) +'，把英文与具体意义联系起来。', book, lo,
                     [wordtext+'。一次看两三项，先理解意思，再听英语；不先要求抄写。',
                      l2['vocab_activity'],
                      '原创节奏练习：'+rhythm+' 先听或慢说，再轻拍节拍；不必追求速度。这是本平台原创语言节奏活动，不是教材原chant或原录音。'],
                     vocab_rows(words),
                     '家长确认：'+l2['vocab_transfer']+' 把独立完成、重听、示范后完成分别记录，不由孩子点击代替确认。',
                     '隔天先抽两个词换素材观察，再复测昨天混淆的一项；不看同一字卡的位置猜答案。',
                     words,
                     [manual(prefix+'-listen','听词找意义',l2['vocab_transfer'],['先只说英文，不翻译、不指答案','至少换一次位置或素材，记首次反应与帮助方式']),
                      manual(prefix+'-chant','拍一拍，说一说',rhythm,['能参与一轮目标词的节奏回应','区分跟随示范与独立接词；不要求按原曲演唱'])])
    lessons.append(l1)
    l2lesson=build_lesson(prefix+'-lesson2',name+'：'+l2['title'],l2['intro'],book,lo+1,
                         l2['steps'],l2['rows'],
                         '家长确认：'+l2['transfer']+' 分别记录听懂、跟读和自主表达；中文帮助题不计独立听力。',
                         '隔天先不示范，'+l2['review'],words,
                         [manual(prefix+'-dialogue','轮到你来回应',l2['transfer'],['理解本课问题或请求，回应与情境相符','成人未给答案；记录原话、动作和提示，不用机器分数代替'])])
    lessons.append(l2lesson)
    laststeps = l3['steps'][:]
    laststeps.append('原创唱读/节奏活动：'+song+' 任选两三句慢说配拍手，先理解再接词；不使用、不仿称教材原旋律或原演唱。')
    if letters:
        laststeps.append('生活字母观察：'+letters['step']+' 只需辨认、指找与联系用途，准备好再尝试读字母名；字母名、字形和拼读能力分别看。')
    l3lesson=build_lesson(prefix+'-lesson3',name+'：'+l3['title'],l3['intro'],book,lo+2,
                         laststeps,l3['rows'],
                         '家长确认：'+l3['transfer'],
                         '隔天换一个物品、人物或排列，再做本课的一项新组合；稳定后加难，不重复刷同一题。',words,
                         [manual(prefix+'-use','换情境试一试',l3['transfer'],['目标词句与当前物品或情境对应','提示和独立表现分开；不把记忆失误全判为英语问题']),
                          manual(prefix+'-song','原创语言拍节奏',song,['理解本次节奏中的目标语言','自愿接词或做动作；不宣称会唱原教材歌曲'])])
    if letters:
        l3lesson['manualTasks'].append(manual(prefix+'-letters','找生活里的字母',letters['task'],['能在字母串或不同字体中指认一项','不把认字母等同会读单词，不强制书写']))
        l3lesson['questions'].append(question(3,letters['row']))
        l3lesson['questions'][-1]['id']=prefix+'-letters-q1'
    lessons.append(l3lesson)
    reviewrows=[l2['rows'][0],l3['rows'][0],vocab_rows(words)[-1]]
    reviewlesson=build_lesson(prefix+'-review',name+'：复习与自查',
                             '把本单元词语和句子连起来使用，找出需要再讲的一项。',book,start+5,
                             ['先不看答案，回忆'+wordtext+'。成人每次只读一个词，等孩子回应后再继续。',
                              '做一次综合观察：'+l2['transfer'],
                              '再做一次变化：'+l3['transfer']+' 本课奖励用于鼓励参与，不能替代证据；教材贴纸的实物粘贴未数字化。'],
                             reviewrows,
                             '家长确认：抽两个词、一个本课句型和一次变化任务；写清任务总数及提示，不能由总分推断全部听说。',
                             '约一周后更换材料复测一项稳定目标和一项薄弱目标；原音频未接入的缺口仍保留。',words,
                             [manual(prefix+'-review-observe','不看答案来一次',l2['transfer'],['先独立尝试，再补讲','记录每项表现，不把贴纸或奖励当掌握'])])
    lessons.append(reviewlesson)
    storylesson=build_lesson(prefix+'-story',name+'：'+story['title'],story['intro'],book,start+6,
                            story['steps'],story['rows'],
                            '家长确认：'+story['transfer']+' 用孩子自己的中文、动作或已有英语说明，理解故事与英语表达分开观察。',
                            '隔天不背全文，换一个故事中的对象提问，并让孩子说明前后关系；必要时再看原页图。',words,
                            [manual(prefix+'-story-tell','把发生的事讲给我听',story['transfer'],['能说明本课具体事件或因果，不只是念一个词','允许中文或动作表达；英语独立表达另记'])])
    lessons.append(storylesson)
    UNITS.append({'id':unitid,'title':('上册' if book.endswith('1a') else '下册')+f' Unit {no} '+name,
                  'bookId':book,'textbookPages':f'{start}—{start+7}','lessons':lessons})
    coverage(book,prefix+'-opening',name+'开篇情境',(start,start+1),'对话',l2['targets'],[l2lesson['id']],
             '原创情境讲解对应开篇语言；未重制完整开篇插图/原录音，不能视为逐项原书活动完全实现。')
    coverage(book,prefix+'-vocabulary','Lesson 1 词语、听辨与活动',lo,'词汇',targets,[l1['id']])
    coverage(book,prefix+'-chant-coverage','Lesson 1 A/C 歌谣',lo,'歌谣',[rhythm],[l1['id']],
             '已实现围绕对应词句的原创节奏任务与人工观察，不是原chant完整复刻。'+AUDIO_GAP)
    coverage(book,prefix+'-lesson2-coverage','Lesson 2 对话与应用',lo+1,'对话',l2['targets'],[l2lesson['id']])
    coverage(book,prefix+'-lesson3-coverage','Lesson 3 应用活动',lo+2,'对话',l3['targets'],[l3lesson['id']])
    coverage(book,prefix+'-song-coverage','唱读与歌曲语言练习',lo+2 if book.endswith('1a') else (54+(0 if no==1 else 1 if no in (2,3) else 2 if no==4 else 3)),
             '歌谣',[song],[l3lesson['id']],
             '上册对应Lesson 3歌曲目标，下册结合附录补充歌曲；提供实际原创语言唱读/拍节奏，不按原旋律演唱。'+AUDIO_GAP)
    if letters:
        coverage(book,prefix+'-letters-coverage','Lesson 3 Letters in life',lo+2,'词汇',letters['targets'],[l3lesson['id']],
                 '有具体字形/标识观察和题目，非只显示字母表；原标识插图及原录音未接入。')
    coverage(book,prefix+'-review-coverage','Review & Rewards',start+5,'复习',targets+l2['targets'],[reviewlesson['id']],
             '有原创综合回忆与逐项人工观察；原书贴纸扫描与拖拽粘贴未实现，参与奖励不等于掌握。')
    coverage(book,prefix+'-story-coverage','Story Time',(start+6,start+7),'故事',story['targets'],[storylesson['id']],
             '已提供与原故事具体事件对应的原创讲解、理解题和复述观察，不复制完整分镜；原故事原声和逐句原文跟读未接入。')
    coverage(book,prefix+'-audio-gap','原教材听力及原曲资源',(start,start+7),'原音频',[],[],AUDIO_GAP)


def section(title,intro,steps,rows,targets,transfer,review='',**kwargs):
    return dict(title=title,intro=intro,steps=steps,rows=rows,targets=targets,transfer=transfer,review=review,**kwargs)


def register_existing():
    for uid in ('english-starter','english-school'):
        old=OLD_UNITS[uid]
        selected=['english-greetings','english-name','english-day-greetings'] if uid=='english-starter' else [
            'english-school-objects','english-ruler-teacher','english-show-and-have','english-class-actions',
            'english-open-close','english-school-story','english-school-review']
        lessons=[]
        for lid in selected:
            l=OLD[lid]
            l['steps']=[step for step in l['steps'] if step['title'] not in ('词语接节奏','把句子拍出来')]
            l['childTitle']=l.get('childTitle',l['title'])
            for s in l['steps']:
                s['childTitle']=s.get('childTitle',s['title'])
                s['childText']=s.get('childText',s['text'])
            for q in l['questions']: q['childPrompt']=q.get('childPrompt',q['prompt'])
            l['manualTasks']=[manual(lid+'-observe','听懂以后自己来',l['transfer'],[
                '先不翻译、不指答案，家长观察首次反应','跟读、提示后完成、独立听懂和主动说分别记录'])]
            lessons.append(l)
        UNITS.append({**old,'lessons':lessons})
    school=UNITS[1]['lessons']
    school[0]['steps'].append({'title':'词语接节奏','childTitle':'词语接节奏',
       'text':'原创节奏：轻拍一下说book，再拍一下说ruler，依次加入pencil、schoolbag、teacher；换顺序接词。这不是教材原chant。',
       'childText':'Book，ruler，pencil！慢慢拍一下，说一个词；再换顺序。'})
    school[0]['manualTasks'].append(manual('english-school-chant','原创词语节奏','拍一下说一个学校词，成人说book，你接一个不同的已知词。',['能对应目标词意义','跟随与自主接词分开；不是原曲演唱']))
    school[4]['steps'].append({'title':'把句子拍出来','childTitle':'把句子拍出来',
       'text':'原创语言唱读：I have a book，I have a ruler，I have a pencil。每句分两拍，孩子换物品接一句，不使用教材原歌曲旋律。',
       'childText':'I have a book！拍两下，再拿起另一件物品，说说你有什么。'})
    school[4]['manualTasks'].append(manual('english-school-song','原创句子唱读','拿起一件物品，慢说I have a ...并拍两下。换物品再接一句。',['物品与句子相符','会跟读不等于自主表达；不宣称原曲完成']))
    coverage('english-1a','a-starter','Starter问候、告别、介绍姓名',(2,3),'对话',
             ['Hello/Hi','Bye/Goodbye','Good morning/afternoon',"I’m ... / My name is ...","What’s your name?"],
             [x['id'] for x in UNITS[0]['lessons']])
    mapping=[('opening',(4,5),'对话',['I have a ruler/pencil/book'],['english-show-and-have']),
             ('words',6,'词汇',['book','ruler','pencil','schoolbag','teacher'],['english-school-objects','english-ruler-teacher']),
             ('chant',6,'歌谣',['五词节奏辨认与接词'],['english-school-objects']),
             ('actions',6,'对话',['Stand up','Sit down','Show me your pencil'],['english-class-actions']),
             ('dialogue',7,'对话',['I have a ...'],['english-show-and-have']),
             ('lesson3',8,'对话',['Open/Close your eyes',"What’s missing?"],['english-open-close']),
             ('song',8,'歌谣',['I have与学校物品的语言唱读'],['english-open-close']),
             ('review',9,'复习',['学校词句综合回忆与贴纸自评'],['english-school-review']),
             ('story',(10,11),'故事',['Show me','Open it/your book','Good night/morning'],['english-school-story'])]
    for ident,pages,kind,targets,ids in mapping:
        coverage('english-1a','a1-'+ident,'School '+ident,pages,kind,targets,ids,
                 ('有实际原创节奏与人工观察；非原曲。'+AUDIO_GAP) if kind=='歌谣' else
                 '原创配套样例；原完整分镜、贴纸交互和原录音未重制，独立听说由家长确认。')
    coverage('english-1a','a1-audio-gap','School原音频缺口',(2,11),'原音频',[],[],AUDIO_GAP)


register_existing()

# Upper book: checked against the text layer, including each Story Time and
# the song/chant appendix (printed 56–57). Unit 1 stays in its historical IDs.

def row(prompt, spoken, correct, wrong1, wrong2, explanation):
    return (prompt, spoken, [correct, wrong1, wrong2], explanation)


def dialogue(title, intro, steps, rows, targets, transfer, activity, vocab_transfer):
    return section(title,intro,steps,rows,targets,transfer,
                   review=transfer,vocab_activity=activity,vocab_transfer=vocab_transfer)


def story_section(title, steps, rows, targets, transfer):
    return section(title,'听清故事里发生了什么，再说说为什么。',steps,rows,targets,transfer)


def application(title, steps, rows, targets, transfer):
    return section(title,'把听过的词句换一个对象使用。',steps,rows,targets,transfer)


unit('english-1a',2,'Face',12,
     [('face','脸'),('ear','耳朵'),('eye','眼睛'),('nose','鼻子'),('mouth','嘴巴')],
     dialogue('指认自己的五官','听懂Touch your ...，用This is my ...介绍自己。',
       ['鼻子是nose，嘴巴是mouth。指着自己的鼻子，可以说This is my nose。',
        'Touch your ear是轻轻碰一下自己的耳朵。先听完整句话，再动手。',
        '交换角色：你说一个词，请大人指一指。再请大人换一个词，你自己来。'],
       [row('Touch your nose要做什么？','Touch your nose.','轻碰鼻子','摸耳朵','拿书','nose指鼻子'),
        row('想介绍自己的嘴巴，该怎么说？','This is my mouth.','This is my mouth.','I have a book.','Goodbye.','介绍自己的一部分用This is my'),
        row('This is my ear介绍的是哪里？','This is my ear.','耳朵','鼻子','嘴巴','ear是耳朵')],
       ['Touch your ...','This is my ...'],'随机说三条五官指令；孩子先做，再任选一项自己介绍。',
       '照着镜子找五官，听到词后指一指；不要碰眼球，也不把手伸进耳鼻。','用英文说eye、ear、nose、mouth、face，换顺序找出自己的对应部位。'),
     application('谁在介绍自己',
       ['my表示我的。两个人分别指着自己的耳朵，都可以说This is my ear。',
        '拿起铅笔说This is my pencil；指眼睛说This is my eye。听句子末尾是什么。',
        '请你先听一句，再决定应该指身体还是拿文具。'],
       [row('This is my eye说的是什么？','This is my eye.','自己的眼睛','自己的铅笔','别人的书','eye是眼睛，my指说话的人自己的'),
        row('介绍自己的尺子选哪句？','This is my ruler.','This is my ruler.','This is my ear.','Good night.','ruler是尺子'),
        row('大人说This is my nose，my指谁的？','This is my nose.','说话的大人自己的','总是孩子的','总是小猫的','my随说话的人变化')],
       ['This is my eye/ear','This is my ruler/pencil'],'大人与孩子轮流指自己的五官或文具，各介绍两次。'),
     story_section('没有尾巴怎么办',
       ['故事里，小伙伴按要求指耳朵、鼻子、嘴和脸，说出自己的身体部位。',
        '后来听到Touch your tail。tail是尾巴，可是有的小伙伴没有尾巴。',
        '没有尾巴时，不必假装有，可以说明I have no tail。先看清不同角色有什么。'],
       [row('tail指什么？','tail','尾巴','耳朵','书包','tail是尾巴'),
        row('I have no tail是什么意思？','I have no tail.','我没有尾巴','我有三条尾巴','摸摸鼻子','no在这里表示没有'),
        row('没有尾巴却被要求摸尾巴，可以怎样回应？','I have no tail.','说明自己没有尾巴','随便指鼻子假装','必须藏起来','根据实际身体情况回应，不机械模仿')],
       ['Touch your tail','I have no tail'],'用一个有尾巴和一个无尾巴的玩偶，说明谁可以执行摸尾巴指令。'),
     'Face，nose，ear；说一个，轻轻指一处。','This is my nose；This is my ear；轮到你，换一处。')

unit('english-1a',3,'Animals',20,
     [('cat','猫'),('dog','狗'),('bird','鸟'),('tiger','老虎'),('monkey','猴子')],
     dialogue('问问这是什么','听懂What’s this，并用It’s a ...说出动物。',
       ['看到一只猫，你可以问What’s this？意思是这是什么。',
        '回答It’s a cat。换成一只狗，回答It’s a dog。a后面说一只动物。',
        '拿出一张动物卡，问一问，再交换角色。先想意思，不急着跟读。'],
       [row('What’s this在问什么？',"What's this?",'这是什么','有几个','你叫什么','这是询问眼前事物'),
        row('眼前是一只狗，怎样回答？',"It's a dog.","It’s a dog.","It’s a cat.","I have a ruler.",'dog是狗'),
        row('It’s a tiger说的是哪种动物？',"It's a tiger.",'老虎','鸟','猴子','tiger是老虎')],
       ['What’s this?','It’s a ...'],'换三张不同画法的动物卡，听问题后回答或指认，口语与听懂分开记。',
       '听Act like a monkey，做一个安全的小动作，再换成bird；动作表达不等于已经会说。','换不同画法的猫狗鸟虎猴卡片，只听英文找图。'),
     application('藏起来也认一认',
       ['把动物玩偶放进小袋，只露出一部分，先猜一猜是什么。',
        '打开后再确认：It’s a bird。发现猜错可以改，不需要坚持刚才的猜测。',
        '你来藏一个玩偶，让大人问What’s this，再揭开一起确认。'],
       [row('It’s a bird说的是谁？',"It's a bird.",'鸟','猫','老虎','bird是鸟'),
        row('想让伙伴模仿猴子选哪句？','Act like a monkey.','Act like a monkey.','Show me a book.','Touch your nose.','act like表示模仿动作'),
        row('一开始猜猫，揭开是狗，应怎么说？',"It's a dog.","It’s a dog.","It’s a cat.",'不再回答','看清实物后可以修正答案')],
       ['Act like a monkey','It’s a bird'],'将动物藏在不同盒子后揭开，孩子说明真实动物；不要只依赖盒子位置。'),
     story_section('动物轮流打招呼',
       ['故事从Good morning开始，小伙伴轮流问What’s this。',
        '先认出猴子和鸟，后来继续遇到别的动物。每次都要看当前对象。',
        '告别时说Bye-bye。见面问候、认动物和告别是三件不同的事。'],
       [row('Good morning用在什么时候？','Good morning.','早上见面','晚上睡前','询问数量','morning是早上'),
        row('想知道眼前的动物是什么，应问哪句？',"What's this?","What’s this?","What’s your name?","How many?",'问事物种类用What’s this'),
        row('Bye-bye表示什么？','Bye-bye.','再见','一只鸟','我的耳朵','用在告别时')],
       ['Good morning','What’s this?','Bye-bye'],'用两个动物玩偶演见面、认动物、告别，孩子安排顺序。'),
     'Cat，dog，bird；听到谁，找到谁。','What’s this？It’s a cat；换一个，换一句。')

unit('english-1a',4,'Numbers',30,
     list(zip(['one','two','three','four','five','six','seven','eight','nine','ten'],['一','二','三','四','五','六','七','八','九','十'])),
     dialogue('有几只动物','用How many ... are there询问数量，逐个数后回答。',
       ['How many birds are there问有几只鸟。先找到鸟，不把别的动物数进去。',
        '一只一只点数，最后一个数就是总数。三只可以回答Three。',
        '换一组动物，数量不相同。每次看清楚再数，不背上次的答案。'],
       [row('How many在问什么？','How many?','数量有多少','是什么颜色','叫什么名字','how many询问数量'),
        row('看到三只鸟，英文数量是什么？','three','Three','Five','Nine','three是三'),
        row('Five表示几个？','five','五个','九个','两个','five表示五')],
       ['How many ... are there?','Five/Nine'],'摆三组1—10以内玩偶，只用英文问数量，观察是英语理解困难还是点数困难。',
       '用手指和圆片对应one到ten；不要求快，点一个说一个。','将1—10的数量卡打乱，成人说数词，孩子拿相应数量；可先只测1—5。'),
     application('换一种排列再数',
       ['六只狗排成一排，你数到six。',
        '把同样的六只狗摆成圈，没有添也没有拿走，仍然是six。',
        '换成四只猫，重新数。英语数词要和真正的数量对应。'],
       [row('six是多少？','six','六','四','十','six表示六'),
        row('四只猫应该回答哪个数词？','four','Four','Two','Eight','four表示四'),
        row('六只狗只换位置，总数怎样？','six','仍是six','一定是ten','一定是one','只改变排列不改变数量')],
       ['How many dogs are there?','Six'],'摆出不同排列的4件与6件物品，用英语问数量，可用动作先表明理解。'),
     story_section('怎样一起分享',
       ['故事里，三个小伙伴收到可以分享的东西，先说Thank you。',
        '分的时候，一个小伙伴给别人一份，又总给自己一份；这样分下去，自己的份数越来越多。',
        '大家说Let’s share。先看看每人分到多少，再讨论怎样调整得更公平。'],
       [row('Thank you表达什么？','Thank you.','谢谢','再见','有几个','收到东西可以表示感谢'),
        row('Let’s share在邀请做什么？',"Let's share.",'一起分享','把全部藏好','摸摸鼻子','share是分享'),
        row('想知道是不是一样多，可以怎样检查？','How many?','数一数每人的份数','只看盘子大小','只看谁先拿','比较实际份数才能讨论分配')],
       ['Thank you','How many are there?','Let’s share'],'用6个大圆片分给3个玩偶，先自己试，再说明是否每人一样多。'),
     'One，two，three，停一停；four，five，six，再数清。','How many？数一数；seven，eight，nine，ten，换一组再来。')

unit('english-1a',5,'Colours',38,
     [('red','红色'),('yellow','黄色'),('blue','蓝色'),('green','绿色'),('black','黑色')],
     dialogue('问问是什么颜色','听懂What colour is it，并用It’s ...描述颜色。',
       ['What colour is it问它是什么颜色，不是问它是什么物品。',
        '同一支铅笔，可以先说It’s a pencil，再说It’s yellow。物品名和颜色回答不同问题。',
        '找一个蓝色物品，再找一个绿色物品。大人问，你来指或说。'],
       [row('What colour is it在问什么？','What colour is it?','颜色','数量','姓名','colour是颜色'),
        row('It’s yellow说的是什么颜色？',"It's yellow.",'黄色','红色','黑色','yellow是黄色'),
        row('一支蓝铅笔，回答颜色用哪句？',"It's blue.","It’s blue.","It’s a pencil.","Five.",'问颜色时回答blue')],
       ['What colour is it?','It’s yellow/black'],'同一颜色换两种物品，再把同一种物品换颜色，观察是否真正听懂颜色。',
       '听Show me red，从不同物品中找红色；不总用同一张卡。','准备五种颜色物品，只说英文颜色，换位置后再找。'),
     application('分清三种问题',
       ['摆三只黑色的鸟。问What’s this，回答It’s a bird。',
        '问How many birds are there，数一数回答Three。',
        '问What colour is it，回答Black。听清楚问的是什么再回答。'],
       [row('问How many，应回答哪一类？','How many birds are there?','数量','颜色','物品名称','how many询问数量'),
        row('问What colour，应回答哪一项？','What colour is it?','Black','Three','Bird','black是颜色词'),
        row('What’s this应回答哪一项？',"What's this?","It’s a bird.",'Three.','Black.','问种类时回答物品名称')],
       ['What’s this?','How many ...?','What colour is it?'],'摆两组有颜色的动物，轮换问种类、数量和颜色，记录混淆了哪类问题。'),
     story_section('气球越来越多',
       ['故事里，小伙伴想要不同颜色的气球，先要红色，再出现别的颜色。',
        '拿到气球以后，继续要一个很大的黑色气球。故事后面出现Help的求助声。',
        '颜色词告诉我们是哪一个；遇到危险要找成人帮忙。我们只用纸卡讲故事，不用气球拉人。'],
       [row('a red balloon是哪种颜色的气球？','a red balloon','红色','绿色','黑色','red是红色'),
        row('a big black balloon包括哪种颜色？','a big black balloon','黑色','蓝色','黄色','black是黑色'),
        row('Help表达什么？','Help!','需要帮助','早上好','谢谢','遇到困难可以明确求助')],
       ['a red balloon','a big black balloon','Help'],'用纸画三种气球，按颜色请求取卡，再用自己的话解释故事里为什么求助。'),
     'Red，blue，green；看看周围，找到一种。','What colour？Yellow；换一件，black；听清再来。')

unit('english-1a',6,'Fruit',46,
     [('apple','苹果'),('pear','梨'),('banana','香蕉'),('orange','橙子')],
     dialogue('喜欢哪种水果','听懂Do you like ...，如实表达喜欢或不喜欢。',
       ['Do you like apples问你喜欢苹果吗。喜欢可以说Yes, I do。',
        '不喜欢可以说No, I don’t。两种回答都可以，按照自己的真实想法。',
        '换成pears或bananas再问；先听清说的是哪种水果。'],
       [row('Do you like bananas问什么？','Do you like bananas?','是否喜欢香蕉','有几个香蕉','香蕉什么颜色','like在这里询问喜好'),
        row('想说喜欢，可以怎样回答？','Yes, I do.','Yes, I do.','No, I don’t.','Goodbye.','肯定回答是Yes, I do'),
        row('想说不喜欢，可以怎样回答？',"No, I don't.",'No, I don’t.','Yes, I do.','Three.','否定回答是No, I don’t')],
       ['Do you like apples/pears/bananas?','Yes, I do. / No, I don’t.'],'问三种水果，尊重真实喜好；换问法或顺序后确认，不把不同喜好判错。',
       '用实物或图卡找水果，听Show me an apple；apple前用an。','四种水果换位置，只说英文取卡，再换另一套画法。'),
     application('给自己的喜好做记录',
       ['画一个喜欢符号和一个不喜欢符号，放在两边。',
        '大人问Do you like pears，你按真实想法放卡，再尝试说Yes, I do或No, I don’t。',
        '也能问猫、狗或颜色的喜好。同伴可以有不同答案。'],
       [row('No, I don’t表示哪一种回应？',"No, I don't.",'不喜欢','一定喜欢','有三个','是否定回应'),
        row('oranges对应哪种水果？','oranges','橙子','苹果','梨','orange是橙子，oranges表示复数'),
        row('伙伴的喜好和你不同，应怎样？','Do you like pears?','尊重不同的真实回答','替他选和自己一样','都判错误','喜好可以不同，主要看听懂并表达')],
       ['Do you like ...?','apples/cats/dogs/colours'],'让孩子问成人两项喜好并记录，观察能否听出Yes与No。'),
     story_section('礼物合不合心意',
       ['故事里，朋友互送礼物，收到时先表示感谢，再看看是什么。',
        '一份礼物是香蕉，另一份是鱼；收礼物的人反应出乎对方意料。',
        '送礼物前可以先问Do you like ...，不能只按自己的喜好猜别人。'],
       [row('A gift for you表示什么？','A gift for you.','给你一份礼物','把书打开','数一数','gift是礼物'),
        row('想知道对方喜欢香蕉吗，怎样问？','Do you like bananas?','Do you like bananas?','What colour is it?','Touch your ear.','用喜好问题了解对方'),
        row('收到不喜欢的礼物可以怎样？','Thank you.','先感谢，再礼貌表达想法','必须假装最喜欢','直接扔掉','感谢和真实喜好可以同时表达')],
       ['A gift for you','Do you like fish/bananas?'],'用香蕉和鱼的纸卡为玩偶选礼物，先问喜好，再说明为什么选这张。'),
     'Apple，pear，orange；banana，换一张。','Do you like pears？听完再答；Yes或No，按你想法。')

# The lower book is scanned: topic, dialogue, story events and appendix targets
# were checked visually in test-results/english-review/sheet0..3.jpg.
unit('english-1b',1,'Classroom',2,
     [('desk','课桌'),('chair','椅子'),('blackboard','黑板'),('on','在上面'),('under','在下面'),('in','在里面')],
     dialogue('东西放在哪里','理解Where is ...，区分on、under、in。',
       ['铅笔放在桌面上，可以说It’s on the desk。on表示在表面上。',
        '放在桌子下方是under the desk；放进盒子里是in the box。每次看清关系。',
        '问Where is the ruler，再按实际位置回答或摆出来。'],
       [row('Where is the ruler在问什么？','Where is the ruler?','尺子在哪里','尺子什么颜色','尺子有几把','where询问位置'),
        row('It’s on the desk表示哪里？',"It's on the desk.",'桌面上','桌子下面','书包里面','on指在上面'),
        row('把东西放进盒子，对应哪个词？','in','in','on','under','in指在里面')],
       ['Where is the ruler?','It’s on/in/under ...'],'拿尺子换三个位置，只用英文问或下指令，记录孩子首次反应。',
       '听Put your schoolbag under the chair，把轻书包放在椅子下；只挪物品，不爬桌椅。','桌椅黑板图卡与三种位置示范混排，听英文找图或摆放。'),
     application('同一个物品换位置',
       ['一只纸苹果可以在课桌上，也可以在椅子下。先听完整个位置。',
        '大人问Where is the apple，孩子先观察，再用动作或短语说明。',
        '交换角色，孩子摆好一个位置，让大人来找。'],
       [row('under the chair是什么位置？','under the chair','椅子下面','桌面上','盒子里面','under指在下面'),
        row('in the schoolbag是什么位置？','in the schoolbag','书包里面','书包上面','椅子下面','in指内部'),
        row('同一把尺子从桌上移到桌下，应怎样？','under the desk','改说under the desk','一直说on the desk','改说blackboard','位置变化，描述也要变化')],
       ['Where is the apple?','on/in/under'],'换苹果、书、尺子和不同位置，至少完成两条没示范过的组合。'),
     story_section('找不到铅笔盒',
       ['故事里，小伙伴先把尺子放进铅笔盒，再把铅笔盒放进书包。',
        '准备回家时却又找铅笔盒，猜是不是在课桌里。',
        '最后发现小狗把铅笔盒叼在嘴里。要根据后来发生的变化找东西，不能只背原来的位置。'],
       [row('一开始尺子放在哪里？','in the pencil box','铅笔盒里','树上','椅子下面','先整理尺子进铅笔盒'),
        row('随后铅笔盒放在哪里？','in the schoolbag','书包里','黑板后','床上','整理后放进书包'),
        row('最后是谁叼着铅笔盒？','in your mouth','小狗','老师','小鸟','故事结尾发现它在小狗嘴里')],
       ['Put my ruler in the pencil box','Where is my pencil box?','in your mouth'],'用纸盒演示整理和寻找，讲清先放在哪、后来到了哪；不让孩子把物品放嘴里。'),
     'Desk，chair，blackboard；看一看，再指到。','On，in，under；放一次，说一次，换个位置。',
     dict(step='观察模拟出口牌的A、B、C、D区标识，指找同一个字母。',task='在自制A/B/C/D分区牌中，听到一个字母名后指找；可先由成人示范一轮。',targets=['A','B','C','D'],row=row('ABCD中排在B后面的字母是？','C','C','A','D','顺序为A、B、C、D；认字母不等于会拼读')))

unit('english-1b',2,'Room',10,
     [('light','灯'),('bed','床'),('door','门'),('box','盒子'),('near','在附近'),('behind','在后面')],
     dialogue('门后面有什么','理解What’s behind ...，在房间中找物品。',
       ['near the bed表示在床附近，behind the door表示在门后。两种关系不同。',
        'What’s behind the door问门后有什么。看到椅子，可以回答A chair。',
        '把一个玩偶放到盒子后面，再让伙伴找。不要到真实门缝里躲藏。'],
       [row('behind the door是什么意思？','behind the door','门后面','床上面','灯里面','behind表示在后面'),
        row('What’s behind the door在问什么？',"What's behind the door?",'门后有什么','门是什么颜色','有多少门','what询问此处的物品'),
        row('near the light是什么意思？','near the light','灯附近','灯里面','灯上方很远处','near表示附近')],
       ['What’s behind the door?','A chair.'],'用桌面房间模型问后面和附近的物品；允许先指认再尝试说词。',
       '用小盒子代替房间，让玩偶分别在盒子后和附近，边看边说behind、near。','用灯床门盒的图卡听词找物，再用玩偶比较near和behind。'),
     application('找找哪里不一样',
       ['摆两个小房间，家具相同，一个灯旁边有书，另一个灯旁边没有书。',
        '问What’s near the light，先看正在问的那个房间。',
        '只移动一个物品，再说有什么变化。不要只背左图或右图。'],
       [row('What’s near the light询问哪里？',"What's near the light?",'灯附近','门后','床下','near the light表示灯附近'),
        row('bed是哪种家具？','bed','床','门','盒子','bed是床'),
        row('box是什么意思？','box','盒子','灯','椅子','box是盒子')],
       ['What’s near the light?','What’s under the desk?'],'给两幅自画房间图移动一件物品，孩子指出位置变化并尝试说短语。'),
     story_section('找礼物的线索',
       ['妈妈请孩子去找礼物。孩子先猜灯附近，再看桌子上和床上。',
        '后来孩子问Under the chair，终于在椅子下面找到礼物。',
        '找到以后说Thank you, Mum。回忆找过哪些地方，再说最后在哪里。'],
       [row('礼物最后在哪里？','under the chair','椅子下面','灯里','门上','故事最后确认在椅子下面'),
        row('Near the light是什么线索？','near the light','灯附近','床上','盒子里','near是附近'),
        row('收到礼物可以说什么？','Thank you, Mum.','Thank you, Mum.','Close your eyes.','I have no tail.','感谢妈妈准备礼物')],
       ['Near the light?','Under the chair?','Thank you, Mum'],'将纸礼物藏在桌面模型椅子下面，孩子讲出两次寻找和最终位置。'),
     'Light，bed，door，box；看清房间找一找。','Near，behind，换位置；问一问，再指一指。',
     dict(step='观察自制EXIT和编号EFGH，发现E、F、G、H可出现在标识里。',task='在EFGH与不同字母的卡片中配对相同字母，再观察一个生活标识。',targets=['E','F','G','H'],row=row('EFGH中哪一个是G？','G','G','E','H','认清G的字形，不用颜色猜')))

unit('english-1b',3,'Toys',18,
     [('plane','飞机'),('ball','球'),('doll','玩偶'),('train','火车'),('car','小汽车'),('bear','玩具熊')],
     dialogue('礼貌地借玩具','用Can I have ...提出请求，听懂同意或暂时不能给。',
       ['想要借玩具，可以问Can I have a car？先问，不直接抢。',
        '对方同意时说Sure. Here you are，把玩具递过来。',
        '对方说Sorry, no，表示暂时不能给。可以换一个请求或等一等。'],
       [row('Can I have a doll在请求什么？','Can I have a doll?','一个玩偶','一杯水','一支笔','doll是玩偶'),
        row('Here you are是什么意思？','Here you are.','给你','在哪里','我饿了','递东西时可以这样说'),
        row('Sorry, no表示什么？','Sorry, no.','抱歉，不能给','一定同意','问颜色','听清回应，尊重对方')],
       ['Can I have a ...?','Sure. Here you are.','Sorry, no.'],'轮流请求两种玩具，成人一次同意一次拒绝，观察是否理解而非重复句子。',
       '玩具排一排，听a plane就拿飞机卡，换词后换动作。','六种玩具换位置，只听英文选取；不要求孩子先读英文。'),
     application('我有两个可以分享',
       ['看看桌上你有哪些玩具。如果有两个球，可以说I have two。',
        '伙伴问Can I have a ball，你愿意分享可以说Sure. Here you are。',
        '换成另一个玩具再问。请求、回答和实际递出的物品要一致。'],
       [row('a train指什么？','a train','一辆火车','一个球','一架飞机','train是火车'),
        row('I have two表示什么？','I have two.','我有两个','我没有','我只要红色','two是二'),
        row('同意递出玩具时选哪句？','Sure. Here you are.','Sure. Here you are.','Sorry, no.','Good night.','语言与递出动作对应')],
       ['Can I have a ball?','I have two.','Here you are.'],'用两个球和一辆车演请求和分享，换人后再试一次。'),
     story_section('分享以后还有得玩吗',
       ['熊猫原来有很多玩具，伙伴分别来请求飞机、车、球和玩偶。',
        '熊猫答应分享，后来发现自己手边没有玩具了。',
        '大家说Let’s share，回到一起玩。分享不只是把东西全部给走，也可以共同使用。'],
       [row('伙伴来找熊猫做什么？','Can I have your plane?','请求玩具','询问颜色','让它睡觉','故事围绕请求与分享玩具'),
        row('I have no toys表示什么？','I have no toys.','我没有玩具了','我有很多玩具','我有两辆火车','no toys表示没有玩具'),
        row('最后怎样继续玩？',"Let's share.",'大家一起分享','各自躲起来','把玩具都扔掉','一起分享能继续共同游戏')],
       ['Can I have your ...?','I have no toys','Let’s share'],'用玩具演示依次借出、发现没有、邀请一起玩的经过，孩子说明解决办法。'),
     'Plane，car，train；ball，doll，bear；指一个，再换一个。','Can I have a ball？Sure，轮到你；换个玩具再请求。',
     dict(step='在自制INFORMATION、JUICE、BANK和LINE卡上找I、J、K、L。',task='将IJKL四张字母卡与词卡里相同字母配对，不要求会读整词。',targets=['I','J','K','L'],row=row('IJKL中紧接J的是？','K','K','I','L','顺序是I、J、K、L')))

unit('english-1b',4,'Food',28,
     [('rice','米饭'),('noodles','面条'),('vegetables','蔬菜'),('fish','鱼'),('chicken','鸡肉'),('eggs','鸡蛋')],
     dialogue('饿了想吃什么','听懂I’m hungry，并用I want ...表达需要。',
       ['I’m hungry表示我饿了。I want noodles表示我想要面条。',
        '要两种食物，可以说I want rice and vegetables。and把两项连起来。',
        '用图片选一份食物，说出需要。吃什么仍由家庭实际安排，不用真的多吃。'],
       [row('I’m hungry表示什么？',"I'm hungry.",'我饿了','我渴了','我要睡觉','hungry是饿了'),
        row('I want noodles想要什么？','I want noodles.','面条','鸡蛋','米饭','noodles是面条'),
        row('rice and vegetables包括哪两样？','rice and vegetables','米饭和蔬菜','鱼和鸡肉','面条和鸡蛋','and连接米饭与蔬菜')],
       ['I’m hungry','I want ...','rice and vegetables'],'用餐盘图卡点一份单项和一份两项组合，观察实际递出的是否匹配。',
       '先听食物英文找图，再问Do you like fish，按真实喜好回答。','六类食物换照片或简图，听词选取，不以孩子必须喜欢某种食物为正确答案。'),
     application('换个角色来点餐',
       ['给玩偶准备菜单：一只猫可以说I’m hungry. I want fish。',
        '换成小朋友，可以按自己想法选择rice、eggs或其他已有食物。',
        '你来点餐，大人来递，再交换。看一看实际给的和说的是否一致。'],
       [row('I want fish请求什么？','I want fish.','鱼','面条','蔬菜','fish是鱼'),
        row('鸡肉用哪个词？','chicken','chicken','eggs','rice','chicken在食物情境指鸡肉'),
        row('想要鸡蛋，可以怎样说？','I want eggs.','I want eggs.','I’m thirsty.','What colour is it?','eggs是鸡蛋')],
       ['I’m a cat','I want fish'],'换两个玩偶角色各点一餐，允许孩子有自己的选择并核对实际物品。'),
     story_section('购物车里的小狗',
       ['故事里，熊猫推着购物车选面条、米饭、蔬菜，车里的小狗不断说饿了。',
        '熊猫继续选鱼和鸡肉。小狗吃东西以后，购物车里出现越来越多空包装。',
        '最后熊猫发现了变化。讲故事时区分熊猫想买什么、小狗做了什么。'],
       [row('谁在推购物车买食物？','I want noodles.','熊猫','小鸟','老师','故事中熊猫购物，小狗在车里'),
        row('I’m hungry是说什么需要？',"I'm hungry.",'想吃东西','想喝水','想借书','hungry指饿'),
        row('故事结尾应注意哪项变化？','Oh, no, Lucky!','食物被吃了，出现空包装','所有食物变成玩具','商店变成教室','观察行为导致的结果')],
       ['I want noodles/rice/vegetables/fish/chicken','I’m hungry'],'用纸卡演买了三项食物、小狗吃掉一项，孩子说明剩什么和为什么。'),
     'Rice，noodles，fish；eggs，chicken，vegetables；听完再选。','I’m hungry，I want rice；换一份，自己说。',
     dict(step='在自制MALE、NO、OPEN、PARKING标识中观察M、N、O、P。',task='将MNOP字母与不同字体的同字母配对，再找一个生活标识。',targets=['M','N','O','P'],row=row('MNOP中哪一个是O？','O','O','M','P','O的字形呈闭合圆环，不等于数字0')))

unit('english-1b',5,'Drink',36,
     [('water','水'),('juice','果汁'),('milk','牛奶'),('tea','茶')],
     dialogue('渴了想喝什么','听懂I’m thirsty和Do you want ...，礼貌回应。',
       ['I’m thirsty表示我渴了。别人问Do you want water，意思是你想要水吗。',
        '需要可以说Yes, please；不需要可以说No, thanks，再说I want juice。',
        '用纸杯图卡来练习，水和茶不要用热液体操作。按真实需要回答。'],
       [row('I’m thirsty表示什么？',"I'm thirsty.",'我渴了','我饿了','我有一辆车','thirsty指渴'),
        row('Yes, please是怎样回应？','Yes, please.','好的，请给我','不用，谢谢','再见','肯定并礼貌回应'),
        row('No, thanks. I want water想要什么？','No, thanks. I want water.','水','茶','果汁','先拒绝所提饮品，再说明想要水')],
       ['I’m thirsty','Do you want water?','Yes, please. / No, thanks.'],'随机提供两类饮品卡，孩子听懂后同意或拒绝并说明想要什么。',
       '听water、juice、milk、tea，选图卡，再用Can I have juice请求一杯。','四种饮品更换杯型与位置，按英文找饮品；不要求实际喝茶。'),
     application('分清饿和渴',
       ['饿了说I’m hungry，渴了说I’m thirsty。两种感觉要分清。',
        '想吃鸡肉可以说I want chicken，想喝水可以说I want water。',
        '听到Do you want ...以后先听最后是什么，再决定要不要。'],
       [row('想喝水的感觉，哪句更合适？',"I'm thirsty.",'I’m thirsty.','I’m hungry.','I have two.','thirsty表示渴了'),
        row('Do you want chicken问什么？','Do you want chicken?','想不想要鸡肉','想不想要果汁','椅子在哪里','chicken是食物鸡肉'),
        row('No, thanks表达什么？','No, thanks.','不用，谢谢','好的，请给我','我有三个','礼貌拒绝可以不接受所提供的东西')],
       ['I’m hungry/thirsty','Do you want ...?'],'用食物和饮品混合卡说三种需求，孩子作相符回应，接受合理的多样选择。'),
     story_section('小老鼠的宴会',
       ['故事里，小老鼠互相询问要不要鱼、鸡肉、牛奶、果汁和茶。',
        '大家礼貌回应，正准备享用时，发现猫出现了，赶紧逃开。',
        '猫说自己饿了。讲讲前面谁在招待谁，后来发生什么变化。'],
       [row('Do you want milk在提供什么？','Do you want milk?','牛奶','米饭','玩具','milk是牛奶'),
        row('宴会中小老鼠为什么跑开？','Oh! A cat!','发现猫来了','有人说早上好','想找尺子','故事转折是猫出现'),
        row('猫说I’m hungry表达什么？',"I'm hungry.",'猫饿了','猫渴了','猫要上学','hungry表示饿')],
       ['Do you want ...?','Yes, please','Oh! A cat!'],'用玩偶演招待、发现猫、离开三个阶段，复述可用中文，英语表达另记。'),
     'Water，juice，milk，tea；听清一杯，再换一杯。','Do you want water？Yes, please；换一杯，听你来答。',
     dict(step='在自制RECYCLE、SOUTH、TICKETS、UP卡上指找Q、R、S、T、U；Q用单独字母牌示范。',task='从QRSTU五张卡找出成人指定字母，换字体再配对一项。',targets=['Q','R','S','T','U'],row=row('QRSTU中排在S后面的字母是？','T','T','Q','U','顺序为Q、R、S、T、U')))

unit('english-1b',6,'Clothes',44,
     [('shirt','衬衫'),('T-shirt','T恤'),('skirt','短裙'),('dress','连衣裙'),('socks','袜子'),('shorts','短裤')],
     dialogue('赞美伙伴的衣服','用I like your ...表达欣赏，听懂并回应Thank you。',
       ['I like your skirt表示我喜欢你的短裙。your指听话的人的。',
        '别人表达欣赏，可以说Thank you。指自己的衣服可以说Look at my dress。',
        '选一件纸衣服，轮流介绍和回应；不比较谁更漂亮或更贵。'],
       [row('I like your skirt指谁的短裙？','I like your skirt.','听话的人的','总是说话的人的','不属于任何人','your指对方的'),
        row('收到赞美可以怎样回答？','Thank you.','Thank you.','Where is it?','No toys.','用感谢作礼貌回应'),
        row('Look at my dress邀请看什么？','Look at my dress.','我的连衣裙','你的袜子','我的椅子','my dress是我的连衣裙')],
       ['I like your skirt/T-shirt','Thank you','Look at my dress'],'用两套纸衣服轮流介绍和赞美，观察my与your是否对应说话者。',
       '听Put on your shirt或Put on your socks，让玩偶穿相应纸衣服，不要求现场换衣服。','六类衣物换颜色后听词选图，区分skirt与dress、shirt与T-shirt。'),
     application('衣服和颜色一起说',
       ['给纸衬衫涂蓝色，可以说Look at my shirt. It’s blue。',
        '给另一件涂成绿色，物品种类不变，颜色变了。',
        '大人说一种衣物和颜色，孩子拿相应卡，再交换角色。'],
       [row('a blue shirt是什么？','a blue shirt','蓝色衬衫','红色连衣裙','黄色袜子','blue修饰shirt'),
        row('socks是什么衣物？','socks','袜子','短裤','T恤','socks是袜子'),
        row('绿色短裤是哪一种组合？','green shorts','green shorts','blue socks','red dress','green是绿，shorts是短裤')],
       ['Look at my shirt. It’s blue.','I like your ...'],'用未示范过的颜色和衣物组合取卡，再尝试一句介绍；用英语理解与颜色辨认分别观察。'),
     story_section('彩虹和新衣服',
       ['故事里的女孩看见美丽的彩虹，然后试着搭配不同颜色的衣物。',
        '红帽子、橙色T恤、绿色短裤、黄色短裙，再到蓝袜子和紫鞋子，颜色越来越丰富。',
        '最后她说自己也很美。你可以用自己的颜色搭配，不需要和别人一样。'],
       [row('故事一开始看见什么？','Beautiful.','彩虹','黑板','购物车','彩虹启发后面的多种颜色'),
        row('green shorts是哪件衣物？','green shorts','绿色短裤','黄色短裙','蓝色袜子','颜色与衣物种类一起听'),
        row('blue socks是什么？','blue socks','蓝袜子','红帽子','橙色T恤','socks是袜子，blue是蓝色')],
       ['red hat','orange T-shirt','green shorts','yellow skirt','blue socks','purple shoes'],'画一套自己的配色，用已有词指认两项并讲清故事里彩虹与衣服的联系。'),
     'Shirt，T-shirt，skirt，dress；socks和shorts，听清再选。','I like your shirt，Thank you；换一件，再来说。',
     dict(step='在自制DVD、WEST、TAXI、YOGURT、ZOO卡上找V、W、X、Y、Z。',task='从VWXYZ中选取指定字母，在另一字体里再找一次；不要求能读这些整词。',targets=['V','W','X','Y','Z'],row=row('VWXYZ中最后一个字母是什么？','Z','Z','V','X','Z是这组及英文字母表的最后一个字母')))


def revision(book, no, start, linked_units, rows, steps):
    lid=f'english-{"a" if book.endswith("1a") else "b"}-revision{no}'
    lesson=build_lesson(lid,f'综合复习 {no}：听清问题再回应',
       '换材料、换顺序，把几个单元学过的语言连起来使用。',book,start,steps,rows,
       '家长从本阶段的词语、句型和操作中各抽一项，换素材观察首次反应，记录具体帮助。',
       '隔天先做一项没做过的组合，遇到困难回到对应课程补讲。',
       tasks=[manual(lid+'-observe','换材料综合观察','从前面三个单元各选一个目标，换实物和顺序，分别观察听懂、回应与独立表达。',
                     ['三项任务分别记录，不用一个总分代替','不翻译、不暗示答案，首次表现与补讲后表现分开'])])
    UNITS.append(dict(id=lid+'-unit',title=('上册' if book.endswith('1a') else '下册')+f' Revision {no}',
                      bookId=book,textbookPages=f'{start}—{start+1}',lessons=[lesson]))
    coverage(book,lid+'-coverage',f'Revision {no}',(start,start+1),'复习',linked_units,[lid],
             '有跨单元词句选择题与换材料人工任务，原书骰子棋盘与原音频未数字化。')


revision('english-1a',1,28,['School','Face','Animals'],[
    row('想知道动物是什么，应问哪句？',"What's this?","What’s this?","What colour is it?","How many?",'问种类用What’s this'),
    row('Show me your ruler要做什么？','Show me your ruler.','出示自己的尺子','摸鼻子','找一只猫','ruler是尺子'),
    row('Touch your ear要碰哪里？','Touch your ear.','耳朵','鼻子','嘴巴','ear是耳朵')],
    ['轮流拿一件文具，说I have a ...，再听一条Show me指令。','换成五官词，听Touch your ...后做动作。','再换动物卡，问What’s this。每次先听清问题，不只重复上一种回答。'])
revision('english-1a',2,54,['Numbers','Colours','Fruit'],[
    row('How many在问什么？','How many?','数量','颜色','喜好','询问数量'),
    row('What colour is it应该回答哪项？','What colour is it?','Blue','Five','Yes, I do','回答颜色词'),
    row('Do you like apples在问什么？','Do you like apples?','是否喜欢苹果','苹果在哪里','苹果有多重','听懂喜好问题')],
    ['摆出几张水果卡，用How many询问总量。','再问一种水果的颜色，听清后回答。','最后问喜好，尊重真实答案。数量、颜色、喜好分别记录。'])
revision('english-1b',1,26,['Classroom','Room','Toys'],[
    row('Where is the book询问什么？','Where is the book?','书在哪里','书是什么颜色','有几本书','where问位置'),
    row('behind the door表示哪里？','behind the door','门后','桌上','盒里','behind表示后面'),
    row('Can I have a ball在做什么？','Can I have a ball?','请求一个球','拒绝喝水','数椅子','can I have提出请求')],
    ['先把文具放上面、里面或下面，听位置问题。','再找房间中附近或后面的物品。','换成玩具请求，先问再拿，听懂Sure或Sorry, no以后回应。'])
revision('english-1b',2,52,['Food','Drink','Clothes'],[
    row('I’m thirsty说明什么？',"I'm thirsty.",'渴了','饿了','有一条裙子','thirsty是渴'),
    row('I want rice请求什么？','I want rice.','米饭','牛奶','衬衫','rice是米饭'),
    row('I like your dress之后，可怎样回应？','Thank you.','Thank you.','I’m hungry.','Where is my ruler?','感谢别人的欣赏')],
    ['先用食物卡说饿了想吃什么。','再用饮品卡说渴了，听懂Do you want并礼貌回应。','最后换衣物卡介绍和欣赏，区分my和your，不把跟读记作独立表达。'])

# Place revision lessons between their corresponding blocks in both books.
def order(u):
    book_order=0 if u['bookId']=='english-1a' else 1
    return book_order,int(u['textbookPages'].split('—')[0])

UNITS.sort(key=order)
lessons=[l for u in UNITS for l in u['lessons']]
assert len({l['id'] for l in lessons})==len(lessons)
assert all(len(l['questions'])>=3 for l in lessons)
for lesson in lessons:
    for q in lesson['questions']:
        assert len(set(q['options']))==len(q['options']) and 0<=q['answer']<len(q['options'])
PATH.write_text(json.dumps(dict(subject='english',title='英语',
    description='一年级上下册主题原创配套初稿；词句、故事、复习与人工听说观察分别记录，非原录音或已验证的整册教学。',
    units=UNITS),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(ROOT/'content/coverage/english.json').write_text(json.dumps(dict(subject='english',books=[
    dict(bookId=b,reviewedPdfPages=list(range(6 if b.endswith('1a') else 5,68 if b.endswith('1a') else 67)),
         items=sorted(items,key=lambda x:x['pdfPage'])) for b,items in COVER.items()]),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':
    print(f'Built {len(lessons)} lessons, {sum(len(l["questions"]) for l in lessons)} questions.')
