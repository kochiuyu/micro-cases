"""Render 50-case Micro and Macro teaching routes under the existing ECO area."""
import json, re
from pathlib import Path
from urllib.parse import quote
from lxml import html
from build_ai_area import Edition, LOCALES, ESC, case_page, author
from sync_collection import render
from sync_case_navigation import render as render_nav

ROOT=Path(__file__).resolve().parents[1]
AREA='Economics, competition and pricing'
CONFIG={
 'microeconomics':{
  'en':'Microeconomics','hk':'微觀經濟學','cn':'微观经济学',
  'intro':{'hk':'由消費者與企業的抉擇出發，探討市場如何運作、規則如何改變誘因。','cn':'从消费者和企业的选择出发，探讨市场如何运行、规则如何改变激励。'},
  'tracks':{'en':['Choice and incentives','Prices and market equilibrium','Firms and competition','Institutions and information','Welfare and strategic decisions'],
            'hk':['選擇與誘因','價格與市場均衡','企業與競爭','制度與資訊','福利與策略抉擇'],
            'cn':['选择与激励','价格与市场均衡','企业与竞争','制度与信息','福利与策略决策']}},
 'macroeconomics':{
  'en':'Macroeconomics','hk':'宏觀經濟學','cn':'宏观经济学',
  'intro':{'hk':'從經濟指標、景氣循環到貨幣政策與增長，每宗個案要求你用數據作一項抉擇。','cn':'从经济指标、经济周期到货币政策与增长，每个案例都要求你用数据作出一项决策。'},
  'tracks':{'en':['Measurement and transmission','Cycles and stabilisation','Money, banking and debt','Open-economy macroeconomics','Growth and structural change'],
            'hk':['經濟衡量與傳導','景氣循環與穩定政策','貨幣、銀行與債務','開放經濟宏觀分析','增長與結構轉型'],
            'cn':['经济衡量与传导','经济周期与稳定政策','货币、银行与债务','开放经济宏观分析','增长与结构转型']}}
}
BASE=700
BY_WEB={'en':'en','hk':'zh-Hant','cn':'zh-Hans'}
WEB_PATH={'en':'','hk':'zh-hk/','cn':'zh-cn/'}
HOME='https://kochiuyu.github.io/micro-cases/'
DESIGN='*{box-sizing:border-box}body{margin:0;background:#faf8f2;color:#172e37;font:17px/1.6 system-ui,sans-serif}main,header{max-width:1050px;width:92%;margin:auto}header{padding:1rem 0;border-bottom:1px solid #bccdc7}nav{display:flex;flex-wrap:wrap;gap:1.25em}a{color:#20574f;text-underline-offset:3px}a:focus-visible{outline:2px solid #99531d;outline-offset:3px}h1{font-size:clamp(2rem,6vw,3.25rem);line-height:1.15;margin:1em 0 .4em}ol{padding:0;list-style:none;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,19rem),1fr));gap:10px;margin:1rem 0 2rem}li{background:white;border:1px solid #bccdc7;border-radius:7px}li a{display:block;padding:.65rem .8rem}li span{display:block;font-size:.8em;font-weight:700}p{max-width:50ch}'

def langlinks(group,key):
    labels=('English','繁體中文','简体中文')
    prefix='../' if key!='en' else ''
    links=[]
    for tag,label in zip(WEB_PATH,labels):
        target=WEB_PATH[tag]+group+'.html'
        href=group+'.html' if tag==key else prefix+target
        current=' aria-current="page"' if tag==key else ''
        links.append(f'<a href="{href}" lang="{BY_WEB[tag]}" hreflang="{BY_WEB[tag]}"{current}>{label}</a>')
    return ''.join(links)

def catalog(group,key,titles):
    cfg=CONFIG[group];name=cfg[key]; lang=BY_WEB[key]
    other='macroeconomics' if group=='microeconomics' else 'microeconomics'
    headprefix='../' if key!='en' else ''
    language='Language' if key=='en' else ('語言' if key=='hk' else '语言')
    title=f'{name} · Micro Cases'
    if key=='en':
        intro='Study 50 cases on choices, incentives, markets and competition.' if group=='microeconomics' else 'Study 50 cases on measurement, policy, open economies and long-run growth.'
    else: intro=cfg['intro'][key]
    out=f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{DESIGN}</style></head><body><header><nav aria-label="{language}">{langlinks(group,key)}<a href="{other}.html">{CONFIG[other][key]}</a><a href="{headprefix}index.html">Micro Cases</a></nav></header><main><h1>{name}</h1><p>{intro}</p>'
    # The old micro cases span themes; preserve their historical code order rather
    # than implying a false thematic partition.
    sections=[(name,titles)] if group=='microeconomics' else [(t,titles[i*10:(i+1)*10]) for i,t in enumerate(cfg['tracks'][key])]
    for label,rows in sections:
        out+=f'<section><h2>{label}</h2><ol>'
        out+=''.join(f'<li><a href="{slug}.html"><span>{code}</span>{ESC(t)}</a></li>' for code,slug,t in rows)
        out+='</ol></section>'
    return out+'</main></body></html>\n'

def build(repo=ROOT,check=False):
    rows={x['id']:x for f in sorted((repo/'authoring'/'economics').glob('*.json')) for x in json.loads(f.read_text())}
    assert len(rows)==50
    mapping=json.loads((repo/'planning'/'economics-collection-map.json').read_text())
    assert set(mapping)==set(CONFIG)
    assert all(len(set(v))==50 and len(v)==50 for v in mapping.values())
    flat=[c for v in mapping.values() for c in v]; assert len(flat)==len(set(flat))==100
    assert {c for c in flat if not c.startswith('ECO-')}==set(rows)
    registry=json.loads((repo/'case-registry.json').read_text())
    old=registry['cases'][:BASE]
    assert len(old)==BASE and old[-1]['code']=='GT-50'
    registry['cases']=old.copy()
    prior={c['code']:c for c in old}
    old_eco={c for c,d in prior.items() if d['area']==AREA}
    assert old_eco=={c for c in flat if c.startswith('ECO-')}
    data=[]
    by_group={}
    for j,(group,ids) in enumerate(mapping.items()):
        cfg=CONFIG[group]; out=[]
        local={}
        for key,L in LOCALES.items():
            v=list(L);v[5]=cfg[key];v[2]=cfg[key];local[key]=tuple(v)
        tracks={k:cfg['tracks'][k] for k in LOCALES}
        by_group[group]=[prior[c] if c in prior else None for c in ids]
        section_base=BASE+len(data)
        edition=Edition('ECO',AREA,group+'.html',section_base,local,tracks,cfg['intro'],'economics/'+group+'.html')
        for slot,cid in enumerate(ids,1):
            if cid not in rows: continue
            i=len(out)+1; legacy_id=section_base+i
            row=rows[cid].copy()
            row['id']=f'ECO-{legacy_id-650:02}'
            assert len(row['sources'])>=5 and len({s['url'] for s in row['sources']})>=5
            for key in LOCALES:
                row[key]=dict(row[key],track=tracks[key][(slot-1)//10] if group=='macroeconomics' else cfg[key])
            slug=row['id'].lower()
            record={'legacy_id':legacy_id,'code':row['id'],'slug':slug,'area':AREA,'title':row['en']['title']}
            by_group[group][slot-1]=record
            registry['cases'].append(record)
            out.append(row)
        data.extend((group,edition,i,row,out) for i,row in enumerate(out,1))
    assert len(registry['cases'])==750 and len(data)==50
    updates={'case-registry.json':json.dumps(registry,ensure_ascii=False,indent=2)+'\n'}
    template=(repo/'tarts.html').read_text()
    for group,edition,i,row,all_new in data:
        slug=row['id'].lower()
        assert (repo/(slug+'-scene.jpg')).is_file()
        for key,L in LOCALES.items(): updates[L[1]+slug+'.html']=case_page(template,row,key,i,all_new,registry,edition)
        updates['authoring/'+slug+'.md']=author(row,i,edition)
    # Extend neighbour navigation only in older ECO pages; their text and URLs stay.
    for c in old:
        if c['area']!=AREA: continue
        name=c['slug']+'.html';src=(repo/name).read_text()
        newer=render_nav(src,registry,c)
        if newer!=src:updates[name]=newer
    # Localized catalogues use existing language versions for the historical cases.
    for group,cases in by_group.items():
        for key,L in LOCALES.items():
            ls=[]
            for c in cases:
                slug=c['slug']; code=c['code']; name=L[1]+slug+'.html'
                src=updates[name] if name in updates else (repo/name).read_text()
                d=html.fromstring(src); title=d.xpath('//main/h1/text()')
                assert len(title)==1,name
                # English supplementary catalogues live under an economics folder.
                ls.append((code,('../' if key=='en' else '')+slug,title[0]))
            name=group+'.html'
            if key=='en':
                updates['economics/'+name]=catalog(group,key,ls).replace('href="index.html">Micro Cases','href="../index.html">Micro Cases').replace('href="zh-hk/','href="../zh-hk/').replace('href="zh-cn/','href="../zh-cn/')
            else:
                updates[L[1]+name]=catalog(group,key,ls).replace(f'href="../{name}" lang="en"',f'href="../economics/{name}" lang="en"')
    # Append new cards within the ECO region so registry/collection sort remains stable.
    s=(repo/'index.html').read_text()
    s=re.sub(r'<p id="economics-catalogues">.*?</p>','',s,count=1)
    s=re.sub(r'<a class="card" href="eco-(?:5[1-9]|[6-9][0-9]|100)\.html".*?</a>','',s)
    links='<p id="economics-catalogues">Economics collections: '
    for k,j in CONFIG.items():
        links+=f'<a href="economics/{k}.html">{j["en"]}</a> (<a href="zh-hk/{k}.html" lang="zh-Hant">繁體</a> · <a href="zh-cn/{k}.html" lang="zh-Hans">简体</a>) '
    s=s.replace('<div class="area-grid">',links.rstrip()+'</p><div class="area-grid">',1)
    for cfg in CONFIG.values():
        option=f'<option>{cfg["en"]}</option>'
        end=s.index('</select>',s.index('<select id="concept">'))
        if option not in s[s.index('<select id="concept">'):end]:s=s[:end]+option+s[end:]
    by_slug={c['slug']:CONFIG[group]['en'] for group,cs in by_group.items() for c in cs}
    def mark(m):
        card=m[0];slug=re.search(r'href="([^"]+)\.html"', card)[1]
        if slug not in by_slug:return card
        topic=by_slug[slug]
        return re.sub(r'data-concepts="([^"]+)"',lambda d:'data-concepts="'+d[1]+('' if topic in d[1].split('|') else '|'+topic)+'"',card,count=1)
    cards_pattern=re.compile(r'<a class="card".*?</a>',re.S)
    s=cards_pattern.sub(mark,s)
    end=[m.end() for m in cards_pattern.finditer(s) if f'data-discipline="{AREA}"' in m[0]][-1]
    cards=[]
    for group,edition,i,row,_ in data:
        slug=row['id'].lower(); t=row['en']; code=row['id']; topic=CONFIG[group]['en']; n=edition.base+i
        cards.append(f'<a class="card" href="{slug}.html" data-case-id="{n}" data-case-code="{code}" data-discipline="{AREA}" data-concepts="{topic}" data-minutes="15"><img width="760" height="389" loading="lazy" alt="" src="{slug}-scene.jpg"><div><span class="tag"><span class="case-code">{code}</span><span class="duration">10–15 minutes</span></span><h3>{ESC(t["title"])}</h3><p>{ESC(t["subtitle"])}</p><span class="discipline">{AREA}</span><small>{topic}</small></div></a>')
    updates['index.html']=render(s[:end]+''.join(cards)+s[end:],registry)
    ledger=(repo/'planning/collection-roadmap.md').read_text()
    ledger=re.sub(r'^# .*','# Micro Cases in Business · Coverage and Economics teaching collections',ledger,count=1)
    ledger=re.sub(r'^\d+ cases are published:.*$','750 cases are published: the original 120 plus 630 approved expansion cases. The 2024 award acknowledgement remains limited to Cases 1–8.',ledger,count=1,flags=re.M)
    members=', '.join(str(c['legacy_id']) for c in registry['cases'] if c['area']==AREA)
    ledger=re.sub(r'^\| '+re.escape(AREA)+r' \|.*$',f'| {AREA} | {members} | [Split Economics plan](economics-teaching-area.md) | 0 | 50 Microeconomics and 50 Macroeconomics cases. |',ledger,count=1,flags=re.M)
    updates['planning/collection-roadmap.md']=re.sub(r'^\| \*\*Total\*\* \|.*$','| **Total** | **750 published** | **0 approved editorial slots** | **0** | |',ledger,count=1,flags=re.M)
    num=(repo/'docs/case-numbering.md').read_text()
    num=re.sub(r'^\| (?:70[1-9]|7[1-4][0-9]|750) \| ECO-\d+ \|.*\n','',num,flags=re.M).rstrip()+'\n'
    num+=''.join(f'| {c["legacy_id"]} | {c["code"]} | [{c["slug"]}.html](../{c["slug"]}.html) | {c["title"].replace("|","∣")} |\n' for c in registry['cases'][BASE:])
    updates['docs/case-numbering.md']=num
    readme=(repo/'README.md').read_text()
    readme=re.sub(r'The collection has \d+ published cases across \d+ teaching areas\.','The collection has 750 published cases across 14 teaching areas.',readme,count=1)
    if 'planning/economics-teaching-area.md' not in readme:
        readme=readme.replace('A [numbering crosswalk]','The Economics area is organised into [Microeconomics](economics/microeconomics.html) and [Macroeconomics](economics/macroeconomics.html), with 50 cases each. See the [Economics teaching plan](planning/economics-teaching-area.md). A [numbering crosswalk]',1)
    updates['README.md']=readme
    for name,value in updates.items():
        f=repo/name
        if check: assert f.read_text()==value,name
        else:f.parent.mkdir(parents=True,exist_ok=True);f.write_text(value,encoding='utf-8')
    print(f'PASS: 50 unique cases per Economics collection; 6 locale catalogues, 150 new classroom files, 750 case registry.')

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check',action='store_true')
    build(check=ap.parse_args().check)
