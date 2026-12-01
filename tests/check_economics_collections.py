"""Guard both study collections without changing historic case identities."""
import copy,hashlib,json,re,subprocess,sys
from pathlib import Path
from urllib.parse import urlsplit
from lxml import html

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from build_economics_collections import CONFIG, BY_WEB, WEB_PATH
from check_decision_prompts import check_markup,presentation_markup

r=json.loads((ROOT/'case-registry.json').read_text())
assert len(r['cases'])==750
prior=[{k:c[k] for k in ('legacy_id','code','slug','area')} for c in r['cases'][:700]]
signature=hashlib.sha256(json.dumps(prior,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
assert signature==(ROOT/'tests/fixtures/published-700-identity-sha256.txt').read_text().strip()
by_code={c['code']:c for c in r['cases']}
m=json.loads((ROOT/'planning/economics-collection-map.json').read_text())
assert list(m)==['microeconomics','macroeconomics']
new_codes=iter(f'ECO-{n}' for n in range(51,101))
expected={}
toc=[]
for group,logical in m.items():
    assert len(logical)==len(set(logical))==50
    toc+=logical
    expected[group]=[by_code[c if c.startswith('ECO-') else next(new_codes)]['slug']+'.html' for c in logical]
assert len(set(toc))==100
home=html.parse(str(ROOT/'index.html'))
for group,title in CONFIG.items():
    cards=home.xpath('//a[@data-concepts and contains(concat("|",@data-concepts,"|"),concat("|",$topic,"|"))]/@href',topic=title['en'])
    assert len(cards)==50 and set(cards)==set(expected[group]),group
    for key,lang in BY_WEB.items():
        p=ROOT/('economics/' if key=='en' else WEB_PATH[key])/(group+'.html')
        d=html.parse(str(p)); doc=d.getroot()
        assert doc.get('lang')==lang and d.xpath('//h1/text()')==[title[key]]
        paths=d.xpath('//main//li/a/@href')
        assert [Path(x).name for x in paths]==expected[group]
        assert all((p.parent/x).is_file() for x in paths)
        for link in d.xpath('//header//a/@href'):
            assert (p.parent/link).is_file(),(p,link)
num=iter(r['cases'][700:])
for cfg in m.values():
    for logical in cfg:
        if logical.startswith('ECO-'):continue
        c=next(num)
        stem=c['slug']
        img=(ROOT/(stem+'-scene.jpg')).read_bytes()
        assert img.startswith(b'\xff\xd8') and img.endswith(b'\xff\xd9')
        for key,lang in BY_WEB.items():
            p=ROOT/WEB_PATH[key]/(stem+'.html')
            d=html.parse(str(p)); assert d.getroot().get('lang')==lang
            assert d.xpath('//main/div[@data-case-code]/@data-case-id')==[str(c['legacy_id'])]
            assert not d.xpath('//main//*[not(ancestor::footer) and starts-with(@href,"http")]')
            assert len(set(d.xpath('//footer//a/@href'))) >= 5
            assert all((p.parent/link).is_file() for link in d.xpath('//nav[@class="lang-switch"]/a/@href'))
            pre,js=p.read_text().split('<script>',1)
            check_markup(pre,stem,key)
            check_markup(presentation_markup(js,stem),stem,key+' slides')
subprocess.run([sys.executable,str(ROOT/'scripts/build_economics_collections.py'),'--check'],check=True)
print('PASS: 50 disjoint cases per subject in three languages, cross-links, 150 presentations, and 700 prior identities retained.')
