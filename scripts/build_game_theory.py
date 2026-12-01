#!/usr/bin/env python3
"""Publishable Game Theory area. Render from trilingual source; never push."""
import argparse, json, re
from pathlib import Path

from build_ai_area import (Edition, LOCALES, ESC, validate, listing, case_page,
                           author, localized_catalogue)
from sync_collection import render

ROOT = Path(__file__).resolve().parents[1]
BASE = 650
AREA = 'Game Theory'
TR = {
    'en':['Strategic interaction','Dynamic and repeated games','Information and incentives','Auctions and market design','Bargaining and cooperation'],
    'hk':['策略互動','動態與重複博弈','資訊與誘因','拍賣與市場設計','議價與合作'],
    'cn':['策略互动','动态与重复博弈','信息与激励','拍卖与市场设计','谈判与合作'],
}
XL = {}
for sheet, title in zip(LOCALES,('Game Theory cases','博弈論個案','博弈论案例')):
    values=list(LOCALES[sheet]);values[5]=title
    XL[sheet]=tuple(values)
GT=Edition('GT',AREA,'game-theory.html',BASE,XL,TR,{
    'hk':'從競爭對手如何回應，到拍賣與議價如何訂立規則。先選定策略，再看條件改變時，你會否改變選擇。',
    'cn':'从竞争对手如何回应，到拍卖和谈判怎样设定规则。先选定策略，再看看条件改变后，你会不会作出不同的选择。',
})

def build(repo, rows, check=False):
    validate(rows,GT)
    assert len(rows)==50, 'Game Theory release must contain all 50 sets'
    registry=json.loads((repo/'case-registry.json').read_text())
    later=len(registry['cases'])>BASE+50
    assert check or not later, 'Do not overwrite later collections'
    prev=registry['cases'][:BASE]
    assert len(prev)==BASE and prev[-1]['code']=='AI-50'
    assert all(c['legacy_id']==BASE+i+1 and c['code']==f'GT-{i+1:02}' for i,c in enumerate(registry['cases'][BASE:BASE+50]))
    registry['cases']=prev+[dict(legacy_id=BASE+i,code=x['id'],slug=x['id'].lower(),area=AREA,title=x['en']['title']) for i,x in enumerate(rows,1)]
    registry['areas']=[a for a in registry['areas'] if a['code']!='GT']+[dict(code='GT',name=AREA,label=AREA)]

    s=(repo/'index.html').read_text()
    s=re.sub(r'<button type="button" class="area-tile" data-area="Game Theory".*?</button>','',s,count=1)
    s=re.sub(r'<option value="Game Theory">.*?</option>','',s,count=1)
    s=re.sub(r'<a class="card" href="gt-\d+\.html".*?</a>','',s)
    s=re.sub(r'<p id="gt-catalogues">.*?</p>','',s,count=1)
    links='<p id="gt-catalogues">Game Theory cases in Chinese: <a href="zh-hk/game-theory.html" lang="zh-Hant" hreflang="zh-Hant">繁體中文</a> · <a href="zh-cn/game-theory.html" lang="zh-Hans" hreflang="zh-Hans">简体中文</a></p>'
    tile='<button type="button" class="area-tile" data-area="Game Theory" aria-pressed="false"><span>GT</span><strong>Game Theory</strong><small>50 cases</small></button>'
    s=s.replace('<div class="area-grid">',links+'<div class="area-grid">'+tile,1)
    end=s.index('</select>',s.index('<select id="discipline">'))
    s=s[:end]+'<option value="Game Theory">GT · Game Theory</option>'+s[end:]
    a=s.index('<select id="concept">');b=s.index('</select>',a)
    for track in TR['en']:
        opt=f'<option>{ESC(track)}</option>'
        if opt not in s[a:b]: s=s[:b]+opt+s[b:]; b+=len(opt)
    end=list(re.finditer(r'<a class="card".*?</a>',s,re.S))[-1].end()
    cards=[]
    for i,x in enumerate(rows,1):
        slug=x['id'].lower();t=x['en'];track=TR['en'][(i-1)//10]
        cards.append(f'<a class="card" href="{slug}.html" data-case-id="{BASE+i}" data-case-code="{x["id"]}" data-discipline="{AREA}" data-concepts="{ESC(track)}" data-minutes="15"><img width="760" height="389" loading="lazy" alt="" src="{slug}-scene.jpg"><div><span class="tag"><span class="case-code">{x["id"]}</span><span class="duration">10–15 minutes</span></span><h3>{ESC(t["title"])}</h3><p>{ESC(t["subtitle"])}</p><span class="discipline">{AREA}</span><small>{ESC(track)}</small></div></a>')
    s=render(s[:end]+''.join(cards)+s[end:],registry)

    ledger=(repo/'planning/collection-roadmap.md').read_text()
    ledger=re.sub(r'^# .*','# Micro Cases in Business · Coverage and Game Theory teaching area',ledger,count=1)
    ledger=re.sub(r'^\d+ cases are published:.*$','700 cases are published: the original 120 plus 580 approved expansion cases. The 2024 award acknowledgement remains limited to Cases 1–8.',ledger,count=1,flags=re.M)
    ledger=re.sub(r'^\| Game Theory \|[^\n]*\n','',ledger,count=1,flags=re.M)
    ids=', '.join(map(str,range(651,701)))
    gtrow=f'| {AREA} | {ids} | [Game Theory teaching-area plan](game-theory-teaching-area.md) | 0 | Choose a move, anticipate responses, and defend a rule change. |\n'
    ledger=re.sub(r'^\| \*\*Total\*\* \|.*$',gtrow+'| **Total** | **700 published** | **0 approved editorial slots** | **0** | |',ledger,count=1,flags=re.M)
    num=(repo/'docs/case-numbering.md').read_text()
    num=re.sub(r'^\| \d+ \| GT-\d+ \|.*\n','',num,flags=re.M).rstrip()+'\n'
    num+=''.join(f'| {BASE+i} | {x["id"]} | [{x["id"].lower()}.html](../{x["id"].lower()}.html) | {x["en"]["title"].replace("|","∣")} |\n' for i,x in enumerate(rows,1))
    readme=(repo/'README.md').read_text()
    readme=re.sub(r'The collection has \d+ published cases across \d+ teaching areas\.', 'The collection has 700 published cases across 14 teaching areas.',readme,count=1)
    if 'planning/game-theory-teaching-area.md' not in readme:
        link=listing('en',GT)
        prefix=f'The [Game Theory teaching area]({link}) offers 50 playable decisions in English, [繁體中文](zh-hk/game-theory.html) and [简体中文](zh-cn/game-theory.html). See the [Game Theory teaching-area plan](planning/game-theory-teaching-area.md). '
        readme=readme.replace('A [numbering crosswalk]',prefix+'A [numbering crosswalk]',1)
    outputs={'case-registry.json':json.dumps(registry,ensure_ascii=False,indent=2)+'\n','index.html':s,'README.md':readme,'planning/collection-roadmap.md':ledger,'docs/case-numbering.md':num}
    for key in ('hk','cn'):outputs[XL[key][1]+GT.catalogue]=localized_catalogue(rows,key,GT)
    template=(repo/'tarts.html').read_text()
    for i,row in enumerate(rows,1):
        slug=row['id'].lower()
        assert (repo/(slug+'-scene.jpg')).is_file()
        for key,loc in XL.items(): outputs[loc[1]+slug+'.html']=case_page(template,row,key,i,rows,registry,GT)
        outputs['authoring/'+slug+'.md']=author(row,i,GT)
    for name, content in outputs.items():
        path=repo/name
        if check:
            if later and name in {'case-registry.json','index.html','README.md','planning/collection-roadmap.md','docs/case-numbering.md'}:continue
            assert path.read_text(encoding='utf-8')==content, name
        else: path.write_text(content,encoding='utf-8')
    print(f'PASS: {len(rows)} Game Theory cases in three languages, {len(outputs)} outputs, with the first 650 entries unchanged.')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check',action='store_true')
    ns=ap.parse_args()
    inputs=sorted((ROOT/'authoring'/'gt').glob('*.json'))
    build(ROOT,sorted([r for f in inputs for r in json.loads(f.read_text())],key=lambda r:r['id']),ns.check)
