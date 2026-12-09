"""Author the textbook opening units as child-facing lessons, retaining existing IDs."""
import json
from pathlib import Path
import pymupdf

ROOT = Path(__file__).resolve().parents[1]

def load(subject):
    return json.loads((ROOT/'content'/f'{subject}.json').read_text(encoding='utf-8'))

def write(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')

def question(identifier, prompt, options, answer, explanation, spoken=None):
    value={'id':identifier,'prompt':prompt,'childPrompt':prompt,'options':options,'answer':answer,'explanation':explanation}
    if spoken:
        value['spoken']=spoken
    return value

def lesson(subject,identifier,title,goal,page,frames,questions,transfer,prerequisites):
    return {'id':identifier,'title':title,'goal':goal,'childIntro':goal,'source':{'bookId':subject+'-1a','pdfPage':page+5,'printedPage':str(page)},'prerequisites':prerequisites,'duration':8,'steps':[{'title':title,'text':text,'childText':text,**({'material':material} if material else {})} for title,text,material in frames],'questions':questions,'transfer':transfer,'reviewPrompt':'隔天先不重讲，换物品或新情境观察；独立、重听、提示后完成分别记录。本组选择题不能替代真实动作和表达。'}

def main():
    if any(unit.get('bookId','').endswith('1b') for subject in ['math','english'] for unit in load(subject)['units']):
        raise RuntimeError('全年课程已建立，禁止用旧开篇样例生成器覆盖；请直接编辑课程数据。')
    # Verify the actual source spans used by the authoring data.
    for subject,start,end in [('math',7,18),('english',7,16)]:
        with pymupdf.open(ROOT/'resources'/'textbooks'/f'{subject}-1a.pdf') as document:
            evidence='\n'.join(f'PDF {page}:\n{document[page-1].get_text()}' for page in range(start,end+1))
            write_path=ROOT/'resources'/'extracted'/f'{subject}-opening-review.txt'
            write_path.write_text(evidence,encoding='utf-8')
    math=load('math')
    current={l['id']:l for u in math['units'] for l in u['lessons']}
    changes={
        'math-count':(2,'一个一个数，知道一共有几个。',[
            '今天来数小圆片。每碰一个，只说一个数。',
            '一、二、三。最后数到三，一共有三个。点点看，每个只数一次。',
            '现在有四个。把它们摆开一些，数量也还是四个。',
            '轮到你自己试一试。慢慢看，认真数。'],{0:{'type':'counters','count':3},1:{'type':'counters','count':3},2:{'type':'counters','count':4,'spread':True}}),
        'math-pair':(6,'一个配一个，看看够不够。',[
            '三个小朋友，每人要一个杯子。杯子够吗？',
            '一个小朋友配一个杯子。都配好了，也没有剩余，就是同样多。',
            '四个小朋友，只有三个杯子。自己配一配，看看谁还没有。'],{0:{'type':'pairs','people':3,'objects':3},1:{'type':'pairs','people':3,'objects':3},2:{'type':'pairs','people':4,'objects':3}}),
        'math-compare':(7,'比较数量，要看有几个。',[
            '大圆片三个，小圆片四个。哪一边的数量更多？',
            '一个配一个，也可以数一数。四个比三个多，圆片大不一定数量多。',
            '两边各有三个，只是间距不同。没有增加或拿走，数量还是相同。'],{0:{'type':'compare','left':3,'right':4,'differentSize':True},2:{'type':'compare','left':3,'right':3,'spread':True}})
    }
    for identifier,(page,intro,texts,materials) in changes.items():
        item=current[identifier]
        item['source']={'bookId':'math-1a','pdfPage':page+5,'printedPage':str(page)}
        item['childIntro']=intro
        for index,step in enumerate(item['steps']):
            step['childText']=texts[index]
            step['childTitle']={'math-count':['看看小圆片','一个一个数','换个排列看看','轮到你来试'],'math-pair':['杯子够不够','一个配一个','自己配一配'],'math-compare':['哪边的数量多','用方法来比较','间距变了，数量呢']}[identifier][index]
            if index in materials:step['material']=materials[index]
        for q in item['questions']:q['childPrompt']=q['prompt']
    spatial=[
        lesson('math','math-up-down','上面与下面','看清两个物体的位置。',9,[
            ('看看位置','红球在盒子的上面。说一说：谁在谁的上面？',{'type':'position','position':'above'}),
            ('换个方向想','盒子在红球的下面。还是同一幅图，我们换一个物体来描述。',{'type':'position','position':'above'}),
            ('自己摆一摆','把一本书放在桌上，再把橡皮放在书上。说说谁在上面，谁在下面。',None)
        ],[
            question('mud1','红球在盒子上面。盒子在红球的哪里？',['上面','下面','无法判断'],1,'同一对物体，红球在上，盒子就在红球的下方。'),
            question('mud2','书放在桌面上。桌面在书的哪里？',['上面','里面','下面'],2,'在这个摆放中，书在桌面上，桌面在书下方。'),
            question('mud3','想把积木放在盒子下面，应该怎么摆？',['盒子在上，积木在下','积木在上，盒子在下','把积木放到盒子里'],0,'下面和里面不同。用两个实物摆出来再说明。')
        ],'用家中安全物品按上下指令摆放，再交换提问者。由成人记录真实操作。',['理解物体与简单指令']),
        lesson('math','math-front-back','前面与后面','先知道朝哪里，再说前后。',9,[
            ('小车要出发','三辆小车都朝右边开。最靠前的小车是第一辆。',{'type':'train'}),
            ('找到参照','蓝车前面是红车，后面是绿车。说位置时，要讲清楚和谁比较。',{'type':'train'}),
            ('自己排一排','用三个玩具排队，让它们面向同一个方向。找出中间玩具的前面和后面。',None)
        ],[
            question('mfb1','小车都朝右开，从左到右是绿车、蓝车、红车。蓝车前面是谁？',['绿车','红车','蓝车自己'],1,'朝右开时，右边更靠前，所以蓝车前面是红车。'),
            question('mfb2','排队向前走，从队头到队尾是小禾、小安、小宁。小安后面是谁？',['小禾','小安','小宁'],2,'小安后面排着小宁，先确认队头方向再比较。'),
            question('mfb3','想说清玩具的前后，先要知道什么？',['玩具朝向哪里','玩具是什么颜色','玩具贵不贵'],0,'方向会影响前后，不能只凭页面左右猜。')
        ],'让三个玩具同向排队，再整队转向；重新判断前后，不能只背左或右。',['能听懂排队和朝向']),
        lesson('math','math-left-right','认识自己的左和右','用自己的身体辨认左右。',10,[
            ('先认识自己的身体','左手和右手各有一个。请身边的大人帮你确认，再分别举起来。',None),
            ('同侧一起找','左手这一侧还有左耳、左肩和左脚；右侧也一样。',None),
            ('认真听，再动作','听清“左”还是“右”，再摸摸相应的耳朵。面对面的人不要当镜子来猜。',None)
        ],[
            question('mlr1','左手这一侧的耳朵，叫什么？',['右耳','左耳','两只都叫右耳'],1,'左右以自己的身体为参照。左手这一侧是左耳。'),
            question('mlr2','大人说“举起你的右手”，这句话让你做什么？',['抬左脚','摸两只耳朵','举起自己的右手'],2,'指令指向自己的右手。是否真正辨认，还要由成人观察动作。'),
            question('mlr3','一个人用左手写字，能说左手变成右手了吗？',['不能，写字习惯不改变左右','能，写字的都叫右手','可以随意叫'],0,'左右不由哪只手写字决定，避免把用右手写字当成定义。')
        ],'家长站在孩子同一朝向，依次发出左耳、右肩、左手等指令，记录真实动作，不只看选择题。',['能接受成人同向示范']),
        lesson('math','math-position-use','听清位置，自己摆放','把位置词用到生活中。',11,[
            ('先听完整要求','把杯子放在书的左边。先确认自己的左边，再摆放。',None),
            ('两步慢慢做','先把书放在中间，再把杯子放在书的左边。一步做完，再做下一步。',{'type':'position','position':'left'}),
            ('换你来说','看看桌上的物品，用上面、下面、前面、后面、左边或右边说一句清楚的话。',None)
        ],[
            question('mpu1','“把杯子放在书的左边”，要先比较哪两件物品？',['杯子和书','杯子和窗户','书和门'],0,'指令指定杯子与书的相对位置。'),
            question('mpu2','没有听清一条摆放要求，怎样做更合适？',['随便放一个地方','请对方再说一次','一直不理会'],1,'可以请求重听。重听需要如实记录，但不是不认真。'),
            question('mpu3','红球在盒子上面。哪句话也描述同一关系？',['盒子在红球上面','红球在盒子里面','盒子在红球下面'],2,'换参照物描述同一关系时，上下词也要相应改变。')
        ],'使用书和杯子完成一条新指令，再让孩子自己出一条。按真实操作与表达分别观察。',['对上下前后及自身左右有初步认识'])
    ]
    math['units']=[{**math['units'][0],'lessons':[current[key] for key in changes]},{'id':'math-position','title':'位置：看清、听懂、摆准确（原创配套）','bookId':'math-1a','textbookPages':'9—13','lessons':spatial}]
    write(ROOT/'content/math.json',math)
    math_items=[
        ('count','数一数','2—5',7,'数量',['一一对应点数','最后数词表示总量'],['math-count'],'图中全部物体分类统计与10以内完整诊断尚未逐项制作。'),
        ('compare','比多少','6—7',11,'数量',['同样多','多、少','一一配对'],['math-pair','math-compare'],'原书各图题不直接等同于在线三题，仍需实物迁移。'),
        ('practice-one','练习一','8',13,'练习',['点数与比较的综合运用'],['math-count','math-pair','math-compare'],'尚未逐题改编原练习，当前为对应能力样例。'),
        ('position','上、下、前、后','9',14,'位置',['明确参照物','识别相对位置'],['math-up-down','math-front-back'],'需成人观察真实摆放和方向转换。'),
        ('left-right','左、右','10',15,'位置',['自身左右','同侧身体部位'],['math-left-right'],'选择题不代表已完成身体动作辨认。'),
        ('practice-two','练习二与生活中的数学','11—13',16,'练习',['按位置指令摆放','描述位置','生活应用'],['math-position-use'],'原贴图、路径题和全部开放任务尚未逐项数字化。')
    ]
    write(ROOT/'content/coverage/math.json',{'subject':'math','bookId':'math-1a','reviewedPdfPages':list(range(7,19)),'items':[{'id':'math-'+identifier,'title':title,'printedPages':pages,'pdfPage':pdf,'kind':kind,'targets':targets,'lessonIds':ids,'status':'sample-ready','note':note} for identifier,title,pages,pdf,kind,targets,ids,note in math_items]})

    english=load('english')
    current={l['id']:l for u in english['units'] for l in u['lessons']}
    frames={
        'english-greetings':(2,'见面问好，离开告别。',[
            ('今天见到你','见到朋友，可以说 Hello！朋友要离开了，就说 Goodbye！',{'type':'greeting'}),
            ('听一听，说一说','Hello！你好。Goodbye！再见。听完一句，再试着回应。',{'type':'greeting'}),
            ('想清楚再选择','看看发生了什么，选一句合适的话。',None)
        ]),
        'english-school-objects':(6,'认识书、书包和铅笔。',[
            ('看看身边的物品','Book 是书，schoolbag 是书包，pencil 是铅笔。点一件，听一听。',{'type':'objects','items':['book','schoolbag','pencil']}),
            ('听声音，找物品','先听清楚，再找一找。位置变了，也要认得出来。',{'type':'listenObjects','items':['book','schoolbag','pencil']}),
            ('自己试一试','现在用刚学到的词，完成几个小任务。',None)
        ]),
        'english-show-and-have':(7,'听懂请求，也说说自己有什么。',[
            ('我有一本书','I have a book. 我有一本书。拿起一本书，试着说给我听。',{'type':'objects','items':['book']}),
            ('请给我看看','Show me a pencil. 请给我看看铅笔。听清物品，再拿出来。',{'type':'listenObjects','items':['book','schoolbag','pencil'],'command':'Show me your {word}.'}),
            ('换一种物品','换成尺子，可以说 I have a ruler. 词换了，句子的意思也跟着变。',{'type':'objects','items':['ruler','pencil']})
        ])
    }
    child_prompts={
        'english-greetings':['第一次见到老师，可以怎么打招呼？','朋友要回家了，你会怎么告别？','一位新朋友走进来了，现在怎么说？'],
        'english-school-objects':['听听 book，找出它。','听听 schoolbag，找出它。','听听 pencil，找出它。'],
        'english-show-and-have':['Show me a book. 你会怎样做？','手里拿着铅笔，哪句话能介绍它？','Show me a schoolbag 和 Show me a book，请你展示的东西一样吗？']
    }
    for identifier,(page,intro,steps) in frames.items():
        item=current[identifier];item['childIntro']=intro;item['source']={'bookId':'english-1a','pdfPage':page+5,'printedPage':str(page)}
        for old,(title,text,material) in zip(item['steps'],steps):
            old['title']=title;old['childText']=text
            if material:old['material']=material
        for q,prompt in zip(item['questions'],child_prompts[identifier]):q['childPrompt']=prompt
    additional=[
        lesson('english','english-name','认识新朋友','问问名字，也介绍自己。',2,[
            ('介绍自己','My name is Lily. 我的名字叫 Lily。也可以说 I’m Lily.',{'type':'name'}),
            ('问问名字','What’s your name? 你叫什么名字？想一想你要怎样回答。',{'type':'name'}),
            ('换你来介绍','Hello! My name is ... 后面接上你的名字。先试一小句，不用急。',None)
        ],[
            question('en1','What’s your name? 是在问什么？',['你叫什么名字','你要去哪儿','你有几支笔'],0,'这是询问对方名字的表达。中文选择题只记录句意理解。','What is your name?'),
            question('en2','名字叫 Lily 的朋友，可以怎样介绍自己？',['Goodbye, book.','My name is Lily.','Show me a pencil.'],1,'My name is 后面可以接自己的名字。要另行观察能否主动说。','My name is Lily.'),
            question('en3','I’m Lily. 和 My name is Lily. 在介绍名字时怎样？',['一个在告别，一个在问物品','两句都只能说早上好','都能介绍自己的名字叫 Lily'],2,'在此情境中，两种方式都能介绍自己的名字。')
        ],'换一位家人做新朋友，用自己的名字交流。区分跟读、提示后说和主动介绍。',['理解见面问候']),
        lesson('english','english-day-greetings','早上好，下午好','根据见面的时间来问候。',3,[
            ('早上的问候','早上见面，可以说 Good morning！',{'type':'day','period':'morning'}),
            ('下午的问候','下午见面，可以说 Good afternoon！Hello 也能用来打招呼。',{'type':'day','period':'afternoon'}),
            ('离开时告别','Bye 和 Goodbye 都可以用来告别。听清情境再回答。',{'type':'greeting'})
        ],[
            question('ed1','想明确说“早上好”，哪一句合适？',['Good afternoon.','Good morning.','Good night.'],1,'Good morning 表示早上好。此题不排斥见面时也说Hello。','Good morning.'),
            question('ed2','想明确说“下午好”，哪一句合适？',['Good afternoon.','Good morning.','Goodbye.'],0,'Good afternoon 用来在下午问候。','Good afternoon.'),
            question('ed3','朋友挥手准备离开，说 Bye。你理解成什么？',['请展示尺子','我的名字','再见'],2,'Bye 是常见告别表达。','Bye!')
        ],'早上或下午实际见面时尝试问候，不要求机械按时间背诵；观察有无成人提示。',['知道早上和下午的生活情境']),
        lesson('english','english-ruler-teacher','尺子和老师','继续学习教材中的两个词。',6,[
            ('看清尺子','Ruler，尺子。它可以帮我们画直线。听一听，再找一把。',{'type':'objects','items':['ruler','pencil']}),
            ('认识老师','Teacher，老师。老师和我们一起学习。听一听这个词。',{'type':'objects','items':['teacher']}),
            ('换一个样子','尺子颜色不同，仍然可以叫 ruler。不要只记住一张图。',{'type':'listenObjects','items':['ruler','book','pencil','teacher']})
        ],[
            question('ert1','听听 ruler，选出它。',['尺子','书包','书'],0,'ruler 是尺子，带中文选项的题只作为词义练习。','ruler'),
            question('ert2','听听 teacher，这个词指什么？',['铅笔','老师','尺子'],1,'teacher 指老师，不是某一件文具。','teacher'),
            question('ert3','换了一把不同颜色的尺子，还能叫 ruler 吗？',['不能，颜色不同就不是尺子','只能叫 pencil','能，颜色不同仍是尺子'],2,'词与物体类别联系，不要只记住某张图片。')
        ],'换一把尺子，仅说英文请孩子指认；teacher用真实人物或新照片观察，照片使用须经许可。',['能区分常见学习用品']),
        lesson('english','english-class-actions','听清指令，再行动','听懂站起、坐下和展示物品。',6,[
            ('站起来','Stand up. 站起来。先听完，再做动作。',{'type':'action','action':'stand'}),
            ('坐下来','Sit down, please. 请坐下。动作不用快，要听清楚。',{'type':'action','action':'sit'}),
            ('展示物品','Show me your ruler. 把你的尺子给我看看。换成 pencil 时，就找铅笔。',{'type':'listenObjects','items':['ruler','pencil','book'],'command':'Show me your {word}.'})
        ],[
            question('eca1','Stand up. 请你做什么？',['坐下','站起来','闭眼'],1,'Stand up 是站起来。是否独立听懂还要观察实际动作。','Stand up.'),
            question('eca2','Sit down, please. 请你做什么？',['坐下','举书包','打开书'],0,'Sit down 是坐下，please表达礼貌请求。','Sit down, please.'),
            question('eca3','Show me your ruler. 请你展示什么？',['书包','书','尺子'],2,'要听清物品词ruler，而不是只模仿成人拿的东西。','Show me your ruler.')
        ],'家长不做示范，随机说两条指令。确保周围安全，由动作记录听懂与提示依赖。',['认识ruler/pencil/book']),
        lesson('english','english-open-close','打开、闭上，少了什么','听懂简单活动中的新要求。',8,[
            ('听懂两个动作','Close your eyes. 闭上眼睛。Open your eyes. 睁开眼睛。你可以先听一听。',{'type':'action','action':'eyes'}),
            ('看看少了什么','What’s missing? 少了什么？摆三件文具，闭眼时藏起一件，再睁眼找一找。',{'type':'objects','items':['book','ruler','pencil']}),
            ('再说说自己有什么','拿起找到的物品，试试 I have a pencil. 换物品，就换后面的词。',{'type':'objects','items':['pencil']})
        ],[
            question('eoc1','Open your eyes. 是什么意思？',['闭上眼睛','睁开眼睛','站起来'],1,'open在这里表示睁开，与close形成对比。','Open your eyes.'),
            question('eoc2','Close your eyes. 是什么意思？',['闭上眼睛','打开书包','向老师问好'],0,'这句话的动作对象是eyes，不是书或书包。','Close your eyes.'),
            question('eoc3','原来有书、尺子、铅笔，现在只看见书和铅笔。少了什么？',['book','pencil','ruler'],2,'少了尺子ruler。此题含中文支架，不等同独立听力。','What is missing?')
        ],'换三件实物做一次缺失观察，成人只给英文指令，另记重听/翻译/提示。教材歌曲旋律与原音频尚未接入。',['认识本课文具']),
        lesson('english','english-school-story','听故事，跟着线索想','把学过的话用到连贯情境中。',10,[
            ('先听故事','小安背着书包来见朋友。他说：I have a schoolbag. 朋友想看书，说：Show me your book. 小安从书包里拿出了书。',{'type':'objects','items':['schoolbag','book']}),
            ('听清打开什么','Open your book. 打开你的书。Open it. 打开它。it 指刚才说到的东西，要听上下文。',{'type':'objects','items':['book']}),
            ('分清问候','早上可以说 Good morning，睡前可以说 Good night。故事里出现了这些话，注意发生的情境。',{'type':'day','period':'night'}),
            ('把话连起来','拿出书包，介绍 I have a schoolbag. 再听 Show me your book，展示书。一次听清一句。',{'type':'listenObjects','items':['schoolbag','book'],'command':'Show me your {word}.'})
        ],[
            question('ess1','Open your book. 请打开什么？',['书','铅笔','尺子'],0,'book是书，不能仅听到open就随便打开一件物品。','Open your book.'),
            question('ess2','刚说到一本书，接着说 Open it。这里 it 指什么？',['任意东西都行','刚才说到的书','老师的名字'],1,'it在此指前面谈到的物品，需结合上下文理解。'),
            question('ess3','睡前想说“晚安”，哪一句合适？',['Good afternoon.','Show me your ruler.','Good night.'],2,'Good night是晚安。理解情境后，再尝试自然使用。','Good night.')
        ],'由家长打开原教材故事逐格共读，再换真实物品做展示与打开指令。在线原创练习不冒称完整讲解了原故事每格内容。',['能理解部分文具词和Show me']),
        lesson('english','english-school-review','文具与课堂小复习','把词汇和指令换个顺序再试。',9,[
            ('先回想，不急着重听','想想我们学了哪些物品。书、尺子、铅笔、书包，它们的英文你记得哪些？',{'type':'objects','items':['book','ruler','pencil','schoolbag']}),
            ('换一换顺序','听一条指令，找相应物品。第一次可以慢一点，再逐渐减少帮助。',{'type':'listenObjects','items':['book','ruler','pencil','schoolbag'],'command':'Show me your {word}.'}),
            ('说一句完整的话','挑一件物品，试着说 I have a ... 不会时可以求助，然后下次再独立试。',None)
        ],[
            question('esr1','哪一个词指书包？',['ruler','schoolbag','teacher'],1,'schoolbag是书包；词义选择不能替代指认真实物品。'),
            question('esr2','拿着尺子介绍“我有一把尺子”，哪句合适？',['I have a ruler.','I have a book.','Good night.'],0,'ruler对应尺子，要根据物品替换句中词。'),
            question('esr3','Show me your pencil. 请求展示什么？',['老师','书包','铅笔'],2,'pencil是铅笔，听懂指令需要后续无翻译实物验证。','Show me your pencil.')
        ],'隔天换物品样式与顺序，不示范，检查词义、指令动作、主动表达三种证据。原教材贴纸任务与歌谣音频尚未数字化。',['已学习本单元开篇词句'])
    ]
    ordered=[current['english-greetings'],additional[0],additional[1],current['english-school-objects'],additional[2],current['english-show-and-have'],additional[3],additional[4],additional[5],additional[6]]
    english['units']=[{'id':'english-starter','title':'Starter：认识新朋友（原创配套）','bookId':'english-1a','textbookPages':'2—3','lessons':ordered[:3]},{'id':'english-school','title':'School：学习用品与课堂表达（原创配套）','bookId':'english-1a','textbookPages':'4—11','lessons':ordered[3:]}]
    write(ROOT/'content/english.json',english)
    rows=[
        ('starter','Starter：问候与介绍','2—3',7,'对话',['Hello/Hi/Bye/Goodbye','Good morning/afternoon','询问姓名与介绍自己'],['english-greetings','english-name','english-day-greetings'],'需要真实对话确认；原对话全部角色轮换未逐项验收。','sample-ready'),
        ('scene','School情境页','4—5',9,'情境',['I have与文具联系'],['english-school-objects','english-show-and-have'],'用原创配套任务练习，原情境所有细节未逐一验证。','sample-ready'),
        ('words','Lesson 1词汇','6',11,'词汇',['ruler/pencil/teacher/book/schoolbag'],['english-school-objects','english-ruler-teacher'],'词义、实物指认、主动表达分别观察。','sample-ready'),
        ('chant','Lesson 1歌谣','6',11,'歌谣',['听教材歌谣','重复听辨'],[],'尚未取得或接入原配套歌谣音频，未标已学。','planned'),
        ('actions','Listen and do','6',11,'动作',['Stand up/Sit down/Show me'],['english-class-actions'],'真实听指令动作由成人观察，选择题不能替代。','sample-ready'),
        ('have','Lesson 2','7',12,'表达',['I have四种文具替换','听后模仿与自主表达'],['english-show-and-have'],'不能用跟读次数代替主动表达。','sample-ready'),
        ('missing','Lesson 3活动','8',13,'活动',['Close/Open your eyes','What’s missing'],['english-open-close'],'需真实物品活动；原版完整游戏尚未数字化。','sample-ready'),
        ('song','Lesson 3歌曲','8',13,'歌曲',['听唱教材歌曲'],[],'未接入原曲、原词全量与配套音频；合成语音不代替原歌。','planned'),
        ('review','Review & Rewards','9',14,'复习',['词句复习','贴纸观察'],['english-school-review'],'原贴纸任务未数字化；复习题为原创配套，不等同原页全部完成。','sample-ready'),
        ('story','Story Time','10—11',15,'故事',['展示与打开物品','Open it上下文','Good night/morning'],['english-school-story'],'需家长对照原故事逐格共读；目前只制作关键表达配套，非全故事改编。','sample-ready')
    ]
    write(ROOT/'content/coverage/english.json',{'subject':'english','bookId':'english-1a','reviewedPdfPages':list(range(7,17)),'items':[{'id':'english-'+identifier,'title':title,'printedPages':pages,'pdfPage':pdf,'kind':kind,'targets':targets,'lessonIds':ids,'status':status,'note':note} for identifier,title,pages,pdf,kind,targets,ids,note,status in rows]})
    print('Prepared math:',sum(len(u['lessons']) for u in math['units']),'English:',len(ordered))

if __name__=='__main__':
    main()
