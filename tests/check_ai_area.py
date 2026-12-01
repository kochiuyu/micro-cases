"""Guard AI case parity, navigable editions and self-contained classroom decks."""
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit
from lxml import html
from check_decision_prompts import check_markup, presentation_markup

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from build_ai_area import validate, listing, LOCALES, AREA, TRACKS

packs=sorted((ROOT/'authoring'/'ai').glob('*.json'))
rows=sorted((x for p in packs for x in json.loads(p.read_text())), key=lambda x:x['id'])
validate(rows)
registry=json.loads((ROOT/'case-registry.json').read_text())
codes=[x['id'] for x in rows]
files={x.lower()+'.html' for x in codes}
assert len(codes)==50 and len(registry['cases'])>=650 and len(registry['areas'])>=13
assert [x['code'] for x in registry['cases'][600:650]]==codes
assert all(x['area']==AREA for x in registry['cases'][600:650])
index=html.parse(str(ROOT/'index.html'))
assert len(index.xpath('//a[@data-discipline=$area and contains(@class,"card")]',area=AREA))==50
assert len(index.xpath('//button[@data-area=$area]',area=AREA))==1
assert len(index.xpath('//option[@value=$area]',area=AREA))==1
assert {x.get('href') for x in index.xpath('//*[@id="ai-catalogues"]/a')}=={'zh-hk/ai.html','zh-cn/ai.html'}
art_hashes=set()
import hashlib
for n,row in enumerate(rows,1):
    slug=row['id'].lower()
    art=(ROOT/(slug+'-scene.jpg')).read_bytes()
    assert art.startswith(b'\xff\xd8') and art.endswith(b'\xff\xd9')
    art_hashes.add(hashlib.sha256(art).hexdigest())
    for loc,L in LOCALES.items():
        page=ROOT/L[1]/(slug+'.html')
        source=page.read_text()
        dom=html.fromstring(source)
        assert dom.attrib['lang']==L[0]
        assert dom.xpath('//h1/text()')==[row[loc]['title']]
        assert dom.xpath('//main/div[@data-case-code=$code]/@data-case-id',code=row['id'])==[str(600+n)]
        assert dom.xpath('//main/h2[1]/text()')==[L[6]]  # fictional label before the vote
        assert row[loc]['reveal'] in dom.xpath('//main/details[1]')[0].text_content()
        assert {x.get('href') for x in dom.xpath('//footer//a')}=={x['url'] for x in row['sources']}
        assert not dom.xpath('//main//*[not(ancestor::footer) and starts-with(@href,"http")]')
        links=dom.xpath('//nav[@class="lang-switch"]/a')
        assert len(links)==3 and {a.get('hreflang') for a in links}=={l[0] for l in LOCALES.values()}
        assert [a.get('hreflang') for a in links if a.get('aria-current')]==[L[0]]
        for k,v in LOCALES.items():
            href=next(a.get('href') for a in links if a.get('hreflang')==v[0])
            assert (page.parent/href).resolve()==(ROOT/v[1]/page.name).resolve()
        img=dom.xpath('//main/img')[0]
        assert (page.parent/img.get('src')).resolve()==(ROOT/(slug+'-scene.jpg')).resolve()
        assert img.get('alt')==row[loc]['alt']
        assert dom.xpath('//main/section[@class="printonly"]//p/text()')[-1]==row[loc]['followup']
        markup,script=source.split('<script>',1)
        check_markup(markup,page.name,loc)
        presentation=presentation_markup(script,page.name)
        check_markup(presentation,page.name,loc+' slides')
        assert 'https://' not in presentation
        slides=json.loads(re.search(r'const rounds=(.*?);let step=0;',script,re.S)[1])
        assert len(slides)==6
        assert 'student-prompt' in slides[2][1] and 'student-prompt' in slides[4][1]
        assert row[loc]['reveal'] not in ''.join(x[1] for x in slides[:3])
assert len(art_hashes)==50, 'Case art files must be distinct'
for k in ('hk','cn'):
    p=ROOT/LOCALES[k][1]/'ai.html'
    expected=TRACKS[k]
    d=html.parse(str(p))
    assert d.xpath('//main/section/h2/text()')==expected
    assert {x.get('href') for x in d.xpath('//main//li/a')}==files
subprocess.run([sys.executable,str(ROOT/'scripts'/'build_ai_area.py'),'--check'],check=True)
print('PASS: AI catalogue coverage, 150 edition routes and language switches, separate reveals, 50 images and optional-only sources.')
