"""Repository checks, not a print-engine or expression-conformance implementation.

The structural checker below implements only the JSON Schema keywords emitted by
build.py. Consumers should use a full Draft 2020-12 validator in production.
"""
from copy import deepcopy
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
import json
import base64
import struct
import zlib
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
def load(path):
    return json.loads((ROOT/path).read_text(encoding='utf-8'))

assets=['index.html','template.schema.json','examples/label.json','examples/image-label.json','examples/conformance.json']
before={p:(ROOT/p).read_bytes() for p in assets}
subprocess.run([sys.executable,str(ROOT/'build.py')],check=True)
assert all((ROOT/p).read_bytes()==data for p,data in before.items()), 'Generated assets were stale'
schema=load('template.schema.json')

def validate(value, rule):
    if '$ref' in rule:
        node=schema
        for segment in rule['$ref'][2:].split('/'): node=node[segment]
        validate(value,node);return
    if 'oneOf' in rule:
        hits=0
        for child in rule['oneOf']:
            try: validate(value,child);hits+=1
            except AssertionError: pass
        assert hits==1, 'oneOf'
    if 'const' in rule: assert value==rule['const'], 'const'
    if 'enum' in rule: assert value in rule['enum'], 'enum'
    kind=rule.get('type')
    if kind:
        valid={'object':isinstance(value,dict),'array':isinstance(value,list),
               'string':isinstance(value,str),'boolean':type(value) is bool,
               'integer':type(value) is int,'number':type(value) in (int,float)}
        assert valid[kind],kind
    if isinstance(value,dict):
        assert all(key in value for key in rule.get('required',[])), 'required'
        properties=rule.get('properties',{})
        if rule.get('additionalProperties') is False: assert not set(value)-set(properties),'unknown field'
        for key,child in properties.items():
            if key in value: validate(value[key],child)
    if isinstance(value,list):
        assert len(value)>=rule.get('minItems',0),'minItems'
        assert len(value)<=rule.get('maxItems',float('inf')),'maxItems'
        if 'items' in rule:
            for item in value: validate(item,rule['items'])
    if isinstance(value,str):
        assert len(value)>=rule.get('minLength',0),'minLength'
        assert len(value)<=rule.get('maxLength',float('inf')),'maxLength'
        if 'pattern' in rule: assert re.search(rule['pattern'],value),'pattern'
    if type(value) in (int,float):
        if 'minimum' in rule: assert value>=rule['minimum'],'minimum'
        if 'maximum' in rule: assert value<=rule['maximum'],'maximum'
        if 'exclusiveMinimum' in rule: assert value>rule['exclusiveMinimum'],'exclusiveMinimum'
        if 'multipleOf' in rule: assert Decimal(str(value))%Decimal(str(rule['multipleOf']))==0,'multipleOf'

# Element IDs accept Chinese in every element schema; variable syntax is unchanged.
for definition in schema['$defs'].values():
    id_rule=definition['properties']['id']
    for value in ['产品名称','二维码_SN01','中文-编号2','_测试','A1','中'*64,'\u3400']:
        validate(value,id_rule)
    for value in ['', '1中文', '含 空格', '产品。名称', '中'*65, '测试\n', '测试😀']:
        try: validate(value,id_rule)
        except AssertionError: pass
        else: raise AssertionError('Invalid ID accepted: '+repr(value))

template=load('examples/label.json')
validate(template,schema)
validate(load('doc/打印模板demo.json'),schema)
extra=deepcopy(template)
extra['elements'] += [
    {'type':'rect','x':1,'y':1,'width':58,'height':38},
    {'type':'barcode','x':3,'y':18,'width':54,'height':18,'content':'AB12','format':'code128'},
    {'type':'text','x':1,'y':1,'content':'OK','fontFamily':'Arial','fontSize':2,'visible':'${gt(Qty,0)}'}]
validate(extra,schema)
# Legal overflow: negative or outside-canvas positions must pass structure checks.
clipped=deepcopy(template)
clipped['elements'][0].update(x=-1, y=45, width=100, overflow='clip')
validate(clipped,schema)
assert schema['$defs']['text']['properties']['overflow']=={'const':'clip','default':'clip'}

image_template=load('examples/image-label.json')
validate(image_template,schema)
image=image_template['elements'][-1]
for mode in ['contain','cover','stretch']:
    sample=deepcopy(image_template);sample['elements'][-1]['fit']=mode
    validate(sample,schema)
raw=base64.b64decode(image['src'].split(',',1)[1],validate=True)
assert raw.startswith(b'\x89PNG\r\n\x1a\n')
position=8; compressed=b''; width=height=None
while position<len(raw):
    size=struct.unpack('>I',raw[position:position+4])[0]
    kind=raw[position+4:position+8];data=raw[position+8:position+8+size]
    crc=struct.unpack('>I',raw[position+8+size:position+12+size])[0]
    assert zlib.crc32(kind+data)&0xffffffff==crc
    if kind==b'IHDR':width,height,depth,color,*_=struct.unpack('>IIBBBBB',data)
    if kind==b'IDAT':compressed+=data
    position+=12+size
assert (width,height,depth,color)==(16,16,8,2)
assert len(zlib.decompress(compressed))==16*(1+16*3)

negative=[]
for field,value in [('src','https://example.com/logo.png'),('src','data:image/png;base64,'),('src','data:image/svg+xml;base64,AAAA'),('fit','auto'),('threshold',256),('threshold',1.5),('width',0)]:
    bad=deepcopy(image_template);bad['elements'][-1][field]=value;negative.append(bad)
bad=deepcopy(image_template);del bad['elements'][-1]['src'];negative.append(bad)

for field,value in [('unit','px'),('version','2.0'),('typo',True)]:
    bad=deepcopy(template);bad[field]=value;negative.append(bad)
for field,value in [('fontSize',0),('rotation',45),('visible','false'),('x',-1001),('width',0),('fontSize',1.23456),('typo',1)]:
    bad=deepcopy(template);bad['elements'][0][field]=value;negative.append(bad)
for bad in negative:
    try: validate(bad,schema)
    except AssertionError: continue
    raise AssertionError('Invalid example unexpectedly accepted')

class Links(HTMLParser):
    def __init__(self): super().__init__();self.links=[];self.ids=[];self.sections=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a:self.ids.append(a['id'])
        if tag=='a' and 'href' in a:self.links.append(a['href'])
        if tag in ('script','link'):
            target=a.get('src') or a.get('href')
            if target:self.links.append(target)
        if tag=='section' and a.get('class')=='spec-section':self.sections+=1

page=(ROOT/'index.html').read_text(encoding='utf-8')
parser=Links();parser.feed(page)
assert parser.sections==15
assert page.index('全部能力总览') < page.index('范围与交付物')
assert '###' not in page, 'Unrendered Markdown heading'
assert len(re.findall(r'class="detail-link"',page))==len(re.findall(r'\[[^\]]+\]\(#[^)]+\)',(ROOT/"SPEC.md").read_text(encoding="utf-8")))
assert len(parser.ids)==len(set(parser.ids)), 'Duplicate HTML IDs'
for link in parser.links:
    if link=='#':continue
    if link.startswith('#'):assert link[1:] in parser.ids,link
    else:assert (ROOT/link).is_file(),link
assert '<script src="assets/app.js">' in page
assert 'TEXT_OVERFLOW' not in page and 'OUT_OF_BOUNDS' not in page
assert '文字溢出不拦截打印' in page
assert '<td>image</td><td>标志、图标、固定插图</td>' in page
assert '图片模板' in page
assert '打印任务' not in page and 'examples/job.json' not in page
for phrase in ['原始资料兼容与取舍','doc/','参考资料','原资料']:
    assert phrase not in page and phrase not in (ROOT/'SPEC.md').read_text(encoding='utf-8')
assert not (ROOT/'examples/job.json').exists()
vectors=load('examples/conformance.json')
assert len(vectors['expressions'])==18
for name in ['SPEC.md','README.md','build.py',*assets]:
    assert not re.search(r'\bMES\b',(ROOT/name).read_text(encoding='utf-8'),re.I), f'Unexpected domain-specific wording: {name}'
print(f'PASS: deterministic build; 15 sections; {len(parser.links)} local links; original + all six element structures; {len(negative)} invalid templates rejected.')
print('Expression vectors supplied for engine implementers; no print engine is executed here.')
