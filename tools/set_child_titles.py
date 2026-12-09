"""Keep child presentation titles separate from parent teaching notes."""
import json
from pathlib import Path
path=Path(__file__).resolve().parents[1]/'content/chinese.json'
data=json.loads(path.read_text(encoding='utf-8'))
titles={
 'chinese-world-1':['今天学什么','准备好啦','听一个故事','你、我、他','看看字的样子','轮到你来试'],
 'chinese-elements-1':['认识身边的字','找找生活里的它们','看看汉字','一、二、三','自己试一试'],
 'chinese-body-1':['说说我们的身体','听故事，讲一讲','看一看，认一认','手和脚还能做什么','再练一点','自己试一试'],
 'chinese-nature-1':['认识自然里的字','听一听，想一想','看看汉字','山、石、田、禾','再认一次','自己试一试'],
 'chinese-rhyme-1':['听听好听的句子','找找谁和谁一对','读一读，听声音','想一想，再说说'],
 'chinese-speaking-1':['听清楚，再行动','先听一句','两步慢慢做','换你来说'],
 'chinese-garden-1':['发现字的不同','看看哪里不一样','九和十','听一小段','说说你的发现'],
 'chinese-reading-1':['挑一本喜欢的书','听一个小故事','讲讲发生了什么','你想问什么']
}
for unit in data['units']:
 for lesson in unit['lessons']:
  if lesson['id'] not in titles:continue
  for index,step in enumerate(lesson['steps']):step['childTitle']=titles[lesson['id']][index]
path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
