#!/usr/bin/env python3
"""Render the AI cases from the reviewed trilingual sources; never fetch or publish."""
import argparse, html, json, re
from pathlib import Path
from dataclasses import dataclass
from urllib.parse import quote, urlsplit

from sync_collection import render
from sync_case_navigation import render as render_nav

ROOT = Path(__file__).resolve().parents[1]
AREA = 'Artificial intelligence in teaching, research and business'
HOME = 'https://kochiuyu.github.io/micro-cases/'
LOCALES = {
    'en': ('en', '', 'All cases', 'Present', 'Print student handout', 'AI cases', 'Fictional classroom scenario', 'Research and practice', 'First vote', 'Your decision', 'Round 2 · New information', 'Second vote', 'Debrief', 'Instructor note', 'Sources and case assumptions · optional reference', 'The classroom organisation, people and figures are fictional unless identified in the background. The sources below are optional reading.', 'Back', 'Next', 'Exit', 'Language', '10–15 minutes', 'cases', 'Give students 2 minutes to read, 3 to make and defend the first choice, 3 to reconsider after the reveal, and 2 to debrief. Ask for one piece of evidence that would change their vote.'),
    'hk': ('zh-Hant', 'zh-hk/', '全部個案', '簡報模式', '列印學生講義', '人工智能個案', '課堂模擬情境', '研究與實務背景', '第一輪抉擇', '你的抉擇', '第二輪：新資訊', '再次抉擇', '討論重點', '教學提示', '資料來源與個案假設（選讀）', '除背景資料另有註明外，課堂情境中的機構、人物及數字均屬虛構。以下資料僅供延伸閱讀。', '上一頁', '下一頁', '退出', '語言', '10 至 15 分鐘', '個案', '先給學生兩分鐘閱讀、三分鐘投票並解釋理由。揭曉新資訊後，再用三分鐘討論及重投，最後用兩分鐘總結。請學生說出哪項證據會令自己改變決定。'),
    'cn': ('zh-Hans', 'zh-cn/', '全部案例', '演示模式', '打印学生讲义', '人工智能案例', '课堂模拟情境', '研究与实践背景', '第一轮决策', '你的决策', '第二轮：新信息', '再次决策', '讨论要点', '教学提示', '资料来源与案例假设（选读）', '除背景资料另有说明外，课堂情境中的机构、人物及数字均为虚构。以下资料仅供拓展阅读。', '上一页', '下一页', '退出', '语言', '10 至 15 分钟', '个案例', '先给学生两分钟阅读、三分钟投票并说明理由。揭晓新信息后，再用三分钟讨论并重新投票，最后用两分钟总结。请学生说出哪一项证据会让自己改变决定。'),
}
TRACKS = {
    'en': ['Learning and assessment', 'Research methods and integrity', 'Work and operations', 'Governance and trust', 'Strategy and economics'],
    'hk': ['學習與評核', '研究方法與學術誠信', '工作與營運', '管治與信任', '策略與經濟'],
    'cn': ['学习与评价', '研究方法与学术诚信', '工作与运营', '治理与信任', '战略与经济'],
}
ESC = html.escape
BASE = 600
MAX = 50

@dataclass(frozen=True)
class Edition:
    prefix: str
    name: str
    catalogue: str
    base: int
    locales: dict
    tracks: dict
    intros: dict
    english_catalogue: str | None = None

AI = Edition('AI', AREA, 'ai.html', BASE, LOCALES, TRACKS, {
    'hk':'從課堂評核、研究設計到企業決策：先選方案，再看新資訊會否改變你的判斷。',
    'cn':'从课堂评价、研究设计到企业决策：先选方案，再看新信息是否会改变你的判断。',
})

def code(i, edition=AI):
    return f'{edition.prefix}-{i:02}'

def listing(locale, edition=AI):
    path = 'index.html?area=' + quote(edition.name, safe='') + '#collection'
    return (edition.english_catalogue or path) if locale == 'en' else edition.catalogue

def switch(slug, locale, edition=AI):
    path = '../' if locale != 'en' else ''
    routes = {k: v[1] + (slug + '.html' if slug else listing(k, edition)) for k,v in edition.locales.items()}
    nav = '<nav class="lang-switch" aria-label="'+edition.locales[locale][19]+'">'
    links = []
    for k,label in zip(edition.locales, ('English','繁體中文','简体中文')):
        lang = edition.locales[k][0]
        if k == locale:
            href = routes[k].removeprefix(edition.locales[k][1])
        else:
            href = path + routes[k]
        current = ' aria-current="page"' if k == locale else ''
        links.append(f'<a href="{href}" lang="{lang}" hreflang="{lang}"{current}>{label}</a>')
    return nav + ''.join(links) + '</nav>'

def alternates(slug, locale, edition=AI):
    routes = {k: HOME + v[1] + (slug + '.html' if slug else listing(k, edition)) for k,v in edition.locales.items()}
    return '<link rel="canonical" href="'+routes[locale]+'">' + ''.join(f'<link rel="alternate" hreflang="{v[0]}" href="{routes[k]}">' for k,v in edition.locales.items())

def p(text):
    return ''.join('<p>'+ESC(part)+'</p>' for part in text.split('\n') if part.strip())

def options(x):
    return '<ol>' + ''.join('<li>'+ESC(t)+'</li>' for t in x['options']) + '</ol>'

def validate(rows, edition=AI):
    assert 1 <= len(rows) <= MAX
    assert [x['id'] for x in rows] == [code(i, edition) for i in range(1,len(rows)+1)], 'Area IDs must be a unique contiguous prefix'
    for x in rows:
        for locale in edition.locales:
            v=x[locale]
            for key in ('title','subtitle','context','decision','reveal','followup','takeaway','alt','anchor'):
                assert isinstance(v.get(key),str) and v[key].strip() and not re.search(r'https?://|<\s*/?\w', v[key]), (x['id'],locale,key)
            assert v['decision'] != v['followup']
            assert len(v['options']) == 3 and len(set(v['options'])) == 3
            assert all(z.strip() and '://' not in z for z in v['options'])
        assert len(x['sources']) >= 5 and len(x['sources']) == len({s['url'].rstrip('/') for s in x['sources']}), x['id']
        for s in x['sources']:
            u=urlsplit(s['url'])
            assert u.scheme=='https' and u.hostname and not u.username
            assert all(s.get(k,'').strip() and '://' not in s[k] for k in ('title',*edition.locales))

def case_page(template, x, loc, index, all_rows, registry, edition=AI):
    lang, prefix, all_label, present, print_label, case_label, scenario, background, first, vote, round2, second, debrief, notes, sources, assumption, back, nxt, exit_label, _, duration, unit, instructor = edition.locales[loc]
    t=x[loc]; i=index; slug=x['id'].lower(); cid=x['id']; n=edition.base+i; root='../' if prefix else ''
    track=t.get('track',edition.tracks[loc][(i-1)//10])
    identity=('MICRO CASE' if loc=='en' else ('微型個案' if loc=='hk' else '微型案例'))
    title=f'{cid} · {ESC(t["title"])} · Micro Cases'
    head=template.split('<header>',1)[0].replace('<html lang="en">',f'<html lang="{lang}">').replace('href="case-navigation.css"',f'href="{root}case-navigation.css"',1)
    head=re.sub(r'<title>.*?</title>',f'<title>{title}</title>'+alternates(slug,loc,edition),head,count=1)
    # Template supplies the existing accessible presentation fitter and print rules.
    head=re.sub(r'<link[^>]+(?:tarts\.html)[^>]*>','',head)
    header=f'<header><a href="{listing(loc, edition)}">{all_label if loc=="en" else case_label}</a><strong>{identity} · {cid}</strong><button id="present">{present}</button><button onclick="window.print()">{print_label}</button></header>'
    img=f'<img class="scene" src="{root}{slug}-scene.jpg" width="760" height="389" alt="{ESC(t["alt"],quote=True)}">'
    def prompt(q): return f'<div class="student-prompt"><strong>{vote}</strong>{p(q)}</div>'
    refs='<div class="references"><p class="source-note">'+assumption+'</p><ol>'+''.join(f'<li><a href="{ESC(s["url"],quote=True)}">{ESC(s["title"])}</a>. {ESC(s[loc])}</li>' for s in x['sources'])+'</ol></div>'
    reveal=p(t['reveal'])+prompt(t['followup'])
    body=(f'<main><div class="meta" data-case-id="{n}" data-case-code="{cid}"><span class="case-code">{cid}</span> · {duration} · {track}</div><h1>{ESC(t["title"])}</h1>{img}'
          f'<h2>{scenario}</h2>{p(t["context"])}<h2>{first}</h2>{options(t)}{prompt(t["decision"])}'
          f'<details><summary>{round2}</summary>{reveal}</details>'
          f'<details><summary>{debrief}</summary>{p(t["takeaway"])}</details>'
          f'<details><summary>{notes}</summary>{p(t.get("instructor",instructor))}</details>'
          f'<footer><details><summary>{sources}</summary>{p(t["anchor"])}{refs}</details></footer>'
          f'<section class="printonly"><div class="space"></div><h2>{round2}</h2>{reveal}<div class="space"></div></section><div class="printonly" id="printed-sources"></div></main>')
    if loc=='en':
        nav=render_nav('<nav class="case-navigation"></nav>',registry,registry['cases'][n-1])
    else:
        def neighbor(j,label):
            if not 1<=j<=len(all_rows): return '<span class="nav-boundary"></span>'
            return f'<a href="{all_rows[j-1]["id"].lower()}.html"><small>{label} · {all_rows[j-1]["id"]}</small><span>{ESC(all_rows[j-1][loc]["title"])}</span></a>'
        nav=f'<nav class="case-navigation" aria-label="{case_label}">{neighbor(i-1,back)}<a href="{edition.catalogue}"><small>{edition.prefix} · {len(all_rows)} {unit}</small><span>{case_label}</span></a>{neighbor(i+1,nxt)}</nav>'
    slides=[[t['title'],img+p(t['subtitle'])],[scenario,p(t['context'])],[first,options(t)+prompt(t['decision'])],
            [round2,p(t['reveal'])],[second,prompt(t['followup'])],[debrief,p(t['takeaway'])]]
    # Slide headings are inserted as HTML by the established presenter.
    slides=[[ESC(h),s] for h,s in slides]
    data=json.dumps(slides,ensure_ascii=False).replace('</','<\\/')
    tail='<dialog'+template.split('<dialog',1)[1]
    tail=re.sub(r'const rounds=.*?;let step=0;',lambda _:f'const rounds={data};let step=0;',tail,flags=re.S,count=1)
    tail=tail.replace("'ACC-01 · '+",f"'{cid} · '+").replace('ACC-01 classroom presentation', cid+' '+('classroom presentation' if loc=='en' else present))
    for original, translated in [('Back',back),('Next',nxt),('Exit',exit_label)]:
        tail=tail.replace(f'>{original}</button>',f'>{translated}</button>')
    return head+header+switch(slug,loc,edition)+body+nav+tail

def author(x,i, edition=AI):
    t=x['en']; cid=x['id']; slug=cid.lower()
    return (f'# {t["title"]}\n\n<!-- legacy-case-id: {edition.base+i} -->\n\n{cid} · 10–15 minutes · {t.get("track",edition.tracks["en"][(i-1)//10])}\n\n'
            f'![{t["alt"]}](../{slug}-scene.jpg)\n\n## Classroom scenario\n\n{t["context"]}\n\n## Opening decision\n\n'
            + ''.join(f'{i}. {o}\n' for i,o in enumerate(t['options'],1))
            + f'\n**Student question:** {t["decision"]}\n\n## Round two\n\n{t["reveal"]}\n\n**Student question:** {t["followup"]}\n\n'
            f'## Debrief\n\n{t["takeaway"]}\n\n## Instructor note\n\n{t.get("instructor",edition.locales["en"][-1])}\n\n'
            f'## Sources and case assumptions · optional reference\n\n{t["anchor"]}\n\n{edition.locales["en"][15]}\n\n'
            + ''.join(f'- [{s["title"]}]({s["url"]}). {s["en"]}\n' for s in x['sources']))

def localized_catalogue(rows,k, edition=AI):
    L=edition.locales[k]; lang=L[0]; title=L[5]
    intro=edition.intros[k]
    style='*{box-sizing:border-box}body{margin:0;background:#faf8f2;color:#172e37;font:17px/1.6 system-ui,sans-serif}main,header{max-width:1050px;width:92%;margin:auto}header{padding:1rem 0;border-bottom:1px solid #bccdc7}nav{display:flex;flex-wrap:wrap;gap:1.25em}a{color:#20574f;text-underline-offset:3px}a:focus-visible{outline:2px solid #99531d;outline-offset:3px}h1{font-size:clamp(2rem,6vw,3.25rem);line-height:1.15;margin:1em 0 .4em}ol{padding:0;list-style:none;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,19rem),1fr));gap:10px;margin:1rem 0 2rem}li{background:white;border:1px solid #bccdc7;border-radius:7px}li a{display:block;padding:.65rem .8rem}li span{display:block;font-size:.8em;font-weight:700}p{max-width:50ch}'
    out=f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · Micro Cases</title>{alternates(None,k,edition)}<style>{style}</style></head><body><header>{switch(None,k,edition)}</header><main><h1>{title}</h1><p>{intro}</p>'
    for i,track in enumerate(edition.tracks[k]):
        group=rows[i*10:(i+1)*10]
        if not group: continue
        out+=f'<section><h2>{track}</h2><ol>'
        for x in group:
            out+=f'<li><a href="{x["id"].lower()}.html"><span>{x["id"]}</span>{ESC(x[k]["title"])}</a></li>'
        out+='</ol></section>'
    return out+'</main></body></html>\n'

def build(repo,rows,write):
    validate(rows)
    registry=json.loads((repo/'case-registry.json').read_text())
    later = any(c['legacy_id'] > BASE+MAX for c in registry['cases'])
    if later and write:
        raise ValueError('Regenerate AI case pages only via a targeted editor after later catalogue releases')
    registry['cases']=[c for c in registry['cases'] if c['legacy_id']<=BASE]
    assert len(registry['cases'])==BASE, 'Build from the full 600-case baseline'
    registry['areas']=[a for a in registry['areas'] if a['code']!='AI']+[dict(code='AI',name=AREA,label='Artificial intelligence')]
    for i,x in enumerate(rows,1):
        registry['cases'].append(dict(legacy_id=BASE+i,code=x['id'],slug=x['id'].lower(),area=AREA,title=x['en']['title']))
    s=(repo/'index.html').read_text()
    s=re.sub(r'<button type="button" class="area-tile" data-area="'+AREA+r'".*?</button>','',s,count=1)
    s=re.sub(r'<option value="'+AREA+r'">.*?</option>','',s,count=1)
    s=re.sub(r'<a class="card" href="ai-\d+\.html".*?</a>','',s)
    s=re.sub(r'<p id="ai-catalogues">.*?</p>','',s,count=1)
    s=s.replace('<div class="area-grid">',f'<div class="area-grid"><button type="button" class="area-tile" data-area="{AREA}" aria-pressed="false"><span>AI</span><strong>Artificial intelligence</strong><small>0 cases</small></button>',1)
    end=s.index('</select>',s.index('<select id="discipline">'))
    s=s[:end]+f'<option value="{AREA}">AI · {AREA}</option>'+s[end:]
    start=s.index('<select id="concept">'); end=s.index('</select>',start)
    for track in TRACKS['en']:
        if f'<option>{track}</option>' not in s[start:end]:
            s=s[:end]+f'<option>{track}</option>'+s[end:];end=s.index('</select>',start)
    s=s.replace('<div class="area-grid">','<p id="ai-catalogues">AI cases in Chinese: <a href="zh-hk/ai.html" lang="zh-Hant" hreflang="zh-Hant">繁體中文</a> · <a href="zh-cn/ai.html" lang="zh-Hans" hreflang="zh-Hans">简体中文</a></p><div class="area-grid">',1)
    cards=[]
    for i,x in enumerate(rows,1):
        slug=x['id'].lower(); t=x['en']; track=TRACKS['en'][(i-1)//10]
        cards.append(f'<a class="card" href="{slug}.html" data-case-id="{BASE+i}" data-case-code="{x["id"]}" data-discipline="{AREA}" data-concepts="{track}" data-minutes="15"><img width="760" height="389" loading="lazy" alt="" src="{slug}-scene.jpg"><div><span class="tag"><span class="case-code">{x["id"]}</span><span class="duration">10–15 minutes</span></span><h3>{ESC(t["title"])}</h3><p>{ESC(t["subtitle"])}</p><span class="discipline">{AREA}</span><small>{track}</small></div></a>')
    end=list(re.finditer(r'<a class="card".*?</a>',s,re.S))[-1].end()
    s=s.replace('.area-grid{display:grid;grid-template-columns:repeat(6,', '.area-grid{display:grid;grid-template-columns:repeat(7,', 1)
    if not later:
        s=render(s[:end]+''.join(cards)+s[end:],registry)
    total=BASE+len(rows)
    led=(repo/'planning/collection-roadmap.md').read_text()
    led=re.sub(r'^# .*', '# Micro Cases in Business · Coverage and AI teaching area',led,count=1)
    led=re.sub(r'^\d+ cases are published:.*$',f'{total} cases are published: the original 120 plus {total-120} approved expansion cases. The 2024 award acknowledgement remains limited to Cases 1–8.',led,count=1,flags=re.M)
    led=re.sub(r'^\| '+re.escape(AREA)+r' \|[^\n]*\n','',led,count=1,flags=re.M)
    oldtotal=re.search(r'^\| \*\*Total\*\* \|.*$',led,re.M)
    ids=', '.join(map(str,range(601,total+1)))
    repl=f'| {AREA} | {ids} | [AI teaching-area plan](ai-teaching-area.md) | {650-total} | Assess what AI changes in teaching, research and business decisions. |\n| **Total** | **{total} published** | **{650-total} approved editorial slots** | **{650-total}** | |'
    led=led[:oldtotal.start()]+repl+led[oldtotal.end():]
    num=(repo/'docs/case-numbering.md').read_text()
    num=re.sub(r'^\| \d+ \| AI-\d+ \|.*\n','',num,flags=re.M).rstrip()+'\n'
    num+=''.join(f'| {BASE+i} | {x["id"]} | [{x["id"].lower()}.html](../{x["id"].lower()}.html) | {x["en"]["title"].replace("|","∣")} |\n' for i,x in enumerate(rows,1))
    readme=(repo/'README.md').read_text()
    readme=re.sub(r'The collection has \d+ published cases across \d+ teaching areas\.',f'The collection has {total} published cases across 13 teaching areas.',readme,count=1)
    if 'planning/ai-teaching-area.md' not in readme:
        readme=readme.replace('A [numbering crosswalk]',f'The [AI teaching area]({listing("en")}) covers learning and assessment, research integrity, operations, governance and strategy in English, [繁體中文](zh-hk/ai.html) and [简体中文](zh-cn/ai.html). See the [AI teaching-area plan](planning/ai-teaching-area.md). A [numbering crosswalk]',1)
    updates={'case-registry.json':json.dumps(registry,ensure_ascii=False,indent=2)+'\n','index.html':s,'README.md':readme,'planning/collection-roadmap.md':led,'docs/case-numbering.md':num}
    for k in ('hk','cn'):
        updates[LOCALES[k][1]+'ai.html']=localized_catalogue(rows,k)
    template=(repo/'tarts.html').read_text()
    for i,x in enumerate(rows,1):
        slug=x['id'].lower()
        assert (repo/(slug+'-scene.jpg')).is_file(), slug+' has no reviewed illustration'
        for k,l in LOCALES.items(): updates[l[1]+slug+'.html']=case_page(template,x,k,i,rows,registry)
        updates['authoring/'+slug+'.md']=author(x,i)
    if write:
        for name,value in updates.items(): (repo/name).write_text(value,encoding='utf-8')
    else:
        for name,value in updates.items():
            if later and name in {'case-registry.json','index.html','README.md','planning/collection-roadmap.md','docs/case-numbering.md'}:
                continue  # Owned by the latest collection release, not the AI section.
            assert (repo/name).read_text(encoding='utf-8')==value, 'Stale generated output: '+name
    print(f'PASS: {len(rows)} cases in three languages, {len(updates)} rendered files; prior IDs preserved.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sources',type=Path,nargs='*')
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    paths=args.sources or sorted((ROOT/'authoring'/'ai').glob('*.json'))
    rows=sorted((x for path in paths for x in json.loads(path.read_text()) ),key=lambda x:x['id'])
    build(ROOT,rows,not args.check)
