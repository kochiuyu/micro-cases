"""Guard the Game Theory routes, language parity and classroom flow."""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from lxml import html

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from build_game_theory import GT, TR, validate
from check_decision_prompts import check_markup, presentation_markup

packs=sorted((ROOT/'authoring'/'gt').glob('*.json'))
rows=sorted([x for f in packs for x in json.loads(f.read_text())],key=lambda r:r['id'])
validate(rows,GT)
assert len(rows)==50
reg=json.loads((ROOT/'case-registry.json').read_text())
prefix=[{k:c[k] for k in ('legacy_id','code','slug','area')} for c in reg['cases'][:650]]
digest=hashlib.sha256(json.dumps(prefix,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
assert digest==(ROOT/'tests/fixtures/published-650-identity-sha256.txt').read_text().strip()
assert len(reg['cases'])>=700 and reg['areas'][-1]['code']=='GT'
assert [c['code'] for c in reg['cases'][650:700]]==[x['id'] for x in rows]
index=html.parse(str(ROOT/'index.html'))
case_names={x['id'].lower()+'.html' for x in rows}
assert set(index.xpath('//a[@data-discipline="Game Theory"]/@href'))==case_names
assert {'zh-hk/game-theory.html','zh-cn/game-theory.html'}==set(index.xpath('//p[@id="gt-catalogues"]/a/@href'))
hashes=set()
for i,row in enumerate(rows,1):
    case=row['id'].lower()+'.html'
    art=(ROOT/(case[:-5]+'-scene.jpg')).read_bytes()
    assert len(art)>10000 and art.startswith(b'\xff\xd8') and art.endswith(b'\xff\xd9')
    hashes.add(hashlib.sha256(art).hexdigest())
    for key,L in GT.locales.items():
        path=ROOT/L[1]/case
        data=path.read_text()
        doc=html.fromstring(data)
        t=row[key]
        assert doc.tag=='html' and doc.get('lang')==L[0]
        assert doc.xpath('//h1/text()')==[t['title']]
        assert doc.xpath('//main/div[@data-case-code=$c]/@data-case-id',c=row['id'])==[str(650+i)]
        assert doc.xpath('//main/h2[1]/text()')==[L[6]]
        assert not doc.xpath('//main//*[not(ancestor::footer) and starts-with(@href,"http")]')
        assert set(doc.xpath('//footer//a/@href'))=={s['url'] for s in row['sources']}
        assert len(doc.xpath('//nav[@class="lang-switch"]/a'))==3
        for locale, other in GT.locales.items():
            link=doc.xpath('//nav[@class="lang-switch"]/a[@hreflang=$lang]/@href',lang=other[0])
            assert len(link)==1 and (path.parent/link[0]).resolve()==(ROOT/other[1]/case)
        markup,script=data.split('<script>',1)
        check_markup(markup,case,key)
        presentation=presentation_markup(script,case)
        check_markup(presentation,case,key+' slides')
        assert 'https://' not in presentation
        slides=json.loads(re.search(r'const rounds=(.*?);let step=0;',script,re.S)[1])
        assert len(slides)==6 and 'student-prompt' in slides[2][1] and 'student-prompt' in slides[4][1]
        assert t['reveal'] not in ''.join(markup for _,markup in slides[:3])
assert len(hashes)==50
for key in ('hk','cn'):
    doc=html.parse(str(ROOT/GT.locales[key][1]/GT.catalogue))
    assert doc.xpath('//main/section/h2/text()')==TR[key]
    assert set(doc.xpath('//main//li/a/@href'))==case_names
subprocess.run([sys.executable,str(ROOT/'scripts'/'build_game_theory.py'),'--check'],check=True)
print('PASS: 50 illustrated cases, all 150 classroom routes, local navigation and optional-only references.')
