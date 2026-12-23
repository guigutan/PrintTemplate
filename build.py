"""Build the offline specification site and protocol assets. Python 3, no dependencies."""
from pathlib import Path
import html
import json
import re
import base64
import struct
import zlib

ROOT = Path(__file__).resolve().parent

def save_json(path, value):
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def number(low=0, high=1000, positive=False):
    return {('exclusiveMinimum' if positive else 'minimum'): low,
            'maximum': high, 'type': 'number', 'multipleOf': 0.0001}

def string(limit=4096, minimum=0):
    return {'type': 'string', 'minLength': minimum, 'maxLength': limit}

def obj(properties, required=()):
    return {'type': 'object', 'properties': properties, 'required': list(required),
            'additionalProperties': False}

common = {
    'id': {'type': 'string', 'pattern': r'^[A-Za-z_\u3400-\u4DBF\u4E00-\u9FFF][A-Za-z0-9_\u3400-\u4DBF\u4E00-\u9FFF-]{0,63}(?![\s\S])'},
    'rotation': {'enum': [0, 90, 180, 270], 'default': 0},
    'visible': {'oneOf': [{'type': 'boolean'}, {'type': 'string', 'pattern': r'^\$\{[\s\S]+\}$', 'maxLength': 1027}], 'default': True}
}
xy = {'x': number(-1000), 'y': number(-1000)}
wh = {'width': number(positive=True), 'height': number(positive=True)}
stroke = {'lineWidth': {**number(0, 10, True), 'default': 0.2},
          'lineStyle': {'const': 'solid', 'default': 'solid'}}

def element(kind, props, required):
    return obj({**common, 'type': {'const': kind}, **props}, ['type', *required])

defs = {
    'text': element('text', {**xy, **wh, 'content': string(), 'fontFamily': string(128, 1),
        'fontSize': number(0, 100, True), 'bold': {'type': 'boolean', 'default': False},
        'align': {'enum': ['left', 'center', 'right'], 'default': 'left'},
        'wrap': {'type': 'boolean', 'default': False},
        'lineHeight': {**number(1, 3), 'default': 1.2},
        'overflow': {'const': 'clip', 'default': 'clip'}},
        ['x', 'y', 'content', 'fontFamily', 'fontSize']),
    'line': element('line', {**{key: number(-1000) for key in ['startX','startY','endX','endY']}, **stroke},
                    ['startX','startY','endX','endY']),
    'rect': element('rect', {**xy, **wh, **stroke}, ['x','y','width','height']),
    'qrcode': element('qrcode', {**xy, 'size': number(positive=True), 'content': string(4096, 1),
        'errorCorrection': {'enum': ['L','M','Q','H'], 'default': 'M'},
        'quietZoneModules': {'type': 'integer', 'minimum': 4, 'maximum': 16, 'default': 4}},
        ['x','y','size','content']),
    'image': element('image', {**xy, **wh,
        'src': {'type':'string', 'minLength':26, 'maxLength':349551,
                'pattern':r'^data:image/(png|jpeg);base64,(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$'},
        'fit': {'enum':['contain','cover','stretch'], 'default':'contain'},
        'threshold': {'type':'integer','minimum':0,'maximum':255,'default':128}},
        ['x','y','width','height','src']),
    'barcode': element('barcode', {**xy, **wh, 'content': string(4096, 1), 'format': {'const': 'code128'},
        'quietZoneModules': {'type': 'integer', 'minimum': 10, 'maximum': 30, 'default': 10}},
        ['x','y','width','height','content','format'])
}
schema = {
    '$schema': 'https://json-schema.org/draft/2020-12/schema',
    'title': 'Label Template 1.0 — template',
    'description': 'Draft 1. Structure only; apply SPEC.md semantic and resource checks as well.',
    **obj({'version': {'const': '1.0'}, 'name': string(128, 1), 'unit': {'const': 'mm'},
        'canvas': obj(wh, ['width','height']),
        'elements': {'type': 'array', 'minItems': 1, 'maxItems': 1000,
                     'items': {'oneOf': [{'$ref': '#/$defs/' + k} for k in defs]}},
        'extensions': {'type': 'object'}}, ['version','name','unit','canvas','elements']),
    '$defs': defs
}
save_json('template.schema.json', schema)

template = {
    'version': '1.0', 'name': '通用信息标签', 'unit': 'mm',
    'canvas': {'width': 60, 'height': 40},
    'elements': [
        {'id':'title','type':'text','x':3,'y':3,'width':54,'height':5,'content':'编码：${ItemCode}', 'fontFamily':'Microsoft YaHei','fontSize':3},
        {'id':'sn','type':'text','x':3,'y':10,'width':32,'height':5,'content':'${SN}','fontFamily':'Arial','fontSize':2.5},
        {'id':'divider','type':'line','startX':3,'startY':16,'endX':57,'endY':16,'lineWidth':0.2},
        {'id':'batch','type':'text','x':3,'y':20,'width':33,'height':4,'content':'批次：${if(isBlank(BatchNo),"N/A",BatchNo)}','fontFamily':'Microsoft YaHei','fontSize':2.5},
        {'id':'date','type':'text','x':3,'y':27,'width':33,'height':4,'content':'${formatDate(now(),"yyyy-MM-dd")}','fontFamily':'Arial','fontSize':2.5},
        {'id':'qr','type':'qrcode','x':39,'y':18,'size':18,'content':'${SN}','errorCorrection':'M','quietZoneModules':4}
    ]
}
save_json('examples/label.json', template)
# Self-contained monochrome fixture: 16x16 RGB PNG, without external assets.
def png_chunk(kind, payload):
    return struct.pack('>I',len(payload))+kind+payload+struct.pack('>I',zlib.crc32(kind+payload)&0xffffffff)
rows=[]
for y in range(16):
    row=bytearray([0])
    for x in range(16):
        black=(x in (1,14) and 1<=y<=14) or (y in (1,14) and 1<=x<=14) or (4<=x<=6 and 4<=y<=11) or (9<=x<=11 and 4<=y<=11)
        row.extend([0 if black else 255]*3)
    rows.append(bytes(row))
png=b'\x89PNG\r\n\x1a\n'+png_chunk(b'IHDR',struct.pack('>IIBBBBB',16,16,8,2,0,0,0))+png_chunk(b'IDAT',zlib.compress(b''.join(rows)))+png_chunk(b'IEND',b'')
image_template=json.loads(json.dumps(template))
image_template['name']='含图片的信息标签'
image_template['elements'][0]['width']=44
image_template['elements'].append({'id':'logo','type':'image','x':50,'y':3,'width':7,'height':7,'src':'data:image/png;base64,'+base64.b64encode(png).decode('ascii'),'fit':'contain','threshold':128})
save_json('examples/image-label.json',image_template)

save_json('examples/conformance.json', {
    'version':'1.0','description':'起始一致性向量。expression 是解码后的表达式主体，expected 为未转文本的求值结果。',
    'context':{'currentTime':'2026-12-16T09:00:00+08:00'},
    'expressions':[
        {'expression':'substr("A😀中文",1,2)','data':{},'expected':'😀中'},
        {'expression':'right("ABC",0)','data':{},'expected':''},
        {'expression':'mid("ABCDE",2,2)','data':{},'expected':'BC'},
        {'expression':'ellipsis("ABCDEFG",5)','data':{},'expected':'AB...'},
        {'expression':'ellipsis("ABCD",2)','data':{},'expected':'..'},
        {'expression':'if(isBlank(BatchNo),"N/A",BatchNo)','data':{},'expected':'N/A'},
        {'expression':'if(true,"OK",num("bad"))','data':{},'expected':'OK'},
        {'expression':'round(-1.235,2)','data':{},'expected':-1.24},
        {'expression':'sum(0.1,0.2)','data':{},'expected':0.3},
        {'expression':'eq(1,"1")','data':{},'expected':False},
        {'expression':'formatNumber(1234.5,"#,##0.00")','data':{},'expected':'1,234.50'},
        {'expression':'formatDate(now(),"yyyyMMdd-HHmmss")','data':{},'expected':'20261216-090000'},
        {'expression':'dateAdd(now(),1,"day")','data':{},'expected':'2026-12-17T01:00:00.000Z'},
        {'expression':'barPad("123",6,"0")','data':{},'expected':'000123'},
        {'expression':'num(" 12")','data':{},'error':'TYPE_ERROR'},
        {'expression':'gt("2",1)','data':{},'error':'TYPE_ERROR'},
        {'expression':'checkDigit("123")','data':{},'error':'UNKNOWN_FUNCTION'},
        {'expression':'formatDate("2026-02-30T00:00:00Z","yyyyMMdd")','data':{},'error':'INVALID_DATE'}
    ],
    'templates':[
        {'content':'$${SN}', 'data':{'SN':'123'}, 'expected':'${SN}'},
        {'content':'${SN}', 'data':{'SN':'${now()}'}, 'expected':'${now()}'},
        {'content':'${Missing}', 'data':{}, 'error':'MISSING_VALUE'}
    ],
    'geometry':[
        {'input':{'x':10,'y':10,'width':6,'height':2,'rotation':90},'expectedBounds':{'left':8,'top':10,'right':10,'bottom':16}},
        {'input':{'mm':25.4,'dpi':203},'expectedDots':203},
        {'input':{'qrMatrixModules':21,'quietZoneModules':4,'outerDots':144},'expected':{'moduleDots':4,'symbolDots':116,'paddingBefore':14,'paddingAfter':14}}
    ]
})

# Small trusted-source Markdown renderer; generated page needs no runtime network.
def inline(text):
    parts = re.split(r'(`[^`]+`|\[[^\]]+\]\(#[^)]+\))', text)
    rendered=[]
    for part in parts:
        if part.startswith('`'):
            rendered.append('<code>'+html.escape(part[1:-1])+'</code>')
        else:
            link=re.fullmatch(r'\[([^\]]+)\]\((#[^)]+)\)',part)
            if link:
                rendered.append('<a class="detail-link" href="'+html.escape(link[2],quote=True)+'">'+html.escape(link[1])+' →</a>')
            else:
                rendered.append(html.escape(part))
    return ''.join(rendered)

def heading_slug(title):
    return re.sub(r'[^\w\s-]', '', title.lower()).replace(' ', '-')

lines = (ROOT/'SPEC.md').read_text(encoding='utf-8').splitlines()
sections=[]
current=None
block=[]
in_code=False
language=''
table=[]
paragraph=[]
listing=[]
def flush():
    if paragraph:
        block.append('<p>'+inline(' '.join(paragraph))+'</p>'); paragraph.clear()
    if table:
        head=table[0]; rows=table[2:]
        block.append('<div class="table-wrap"><table><thead><tr>'+''.join('<th>'+inline(c)+'</th>' for c in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+inline(c)+'</td>' for c in row)+'</tr>' for row in rows)+'</tbody></table></div>'); table.clear()
    if listing:
        block.append('<ol>'+''.join('<li>'+inline(x)+'</li>' for x in listing)+'</ol>'); listing.clear()

for line in lines:
    if line.startswith('```'):
        if in_code:
            block.append('<div class="code-head"><span>'+html.escape(language or 'text')+'</span><button class="copy" type="button">复制</button></div><pre><code>'+html.escape('\n'.join(code))+'</code></pre>')
            in_code=False
        else:
            flush(); in_code=True; language=line[3:]; code=[]
        continue
    if in_code: code.append(line); continue
    if line.startswith('## '):
        flush()
        if current: sections.append((current, '\n'.join(block)))
        current=line[3:]; block=[]; continue
    if not current: continue
    if line.startswith('### '):
        flush(); block.append('<h3>'+inline(line[4:])+'</h3>'); continue
    if line.startswith('|'):
        table.append([c.strip() for c in line.strip('|').split('|')]); continue
    if re.match(r'^\d+\. ',line):
        listing.append(re.sub(r'^\d+\. ','',line)); continue
    if not line.strip(): flush()
    else: paragraph.append(line)
flush()
sections.append((current,'\n'.join(block)))
nav=''.join(f'<a href="#s{i}" data-nav="s{i}"><span>{i+1:02}</span>{html.escape(title.split(" / ",1)[-1])}</a>' for i,(title,_) in enumerate(sections))
body=''.join(f'<section id="s{i}" class="spec-section"><span class="heading-anchor" id="{heading_slug(title)}"></span><h2>{html.escape(title.split(" / ",1)[-1])}</h2>{content}</section>' for i,(title,content) in enumerate(sections))
page='''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="通用标签 JSON 模板协议草案：布局、表达式、条码编码与渲染约束，含 Markdown 和 JSON Schema 下载。"><title>通用标签模板规范</title><link rel="stylesheet" href="assets/style.css"></head>
<body><header><a class="brand" href="#"><span class="mark">▥</span> 标签模板</a><div class="header-right"><span class="draft">● 1.0 · 评审草案</span><a class="download" href="SPEC.md" download>下载 Markdown ↗</a></div></header>
<aside><div class="sidebar-label">规范目录</div><label class="search"><span>⌕</span><input id="search" type="search" placeholder="搜索约束、字段、函数…" aria-label="搜索规范"><kbd>/</kbd></label><nav>''' +nav+'''</nav></aside>
<main><div id="overview"><div class="overview-title"><h1>通用标签模板规范</h1><a class="example-download" href="examples/label.json" download>下载示例模板 ↓</a></div><p class="version-meta">1.0.0-draft.1 · 更新于 2026-12-22</p></div><div id="results" role="status" aria-live="polite"></div>'''+body+'''
<section class="downloads" id="downloads"><h2>下载资源</h2><p>Markdown 适合提供给开发；Schema 用于结构校验。所有文件均可离线使用。</p><div class="resource-grid"><a href="SPEC.md" download><b>Markdown 规范 ↗</b><span>完整规则 · AI 阅读</span></a><a href="template.schema.json" download><b>JSON Schema ↗</b><span>Draft 2020-12 · 模板结构</span></a><a href="examples/label.json" download><b>示例模板 ↗</b><span>60×40mm · 信息标签</span></a><a href="examples/image-label.json" download><b>图片模板 ↗</b><span>内嵌 PNG · 完整示例</span></a><a href="examples/conformance.json" download><b>一致性向量 ↗</b><span>表达式 · 转义 · 几何</span></a></div></section></main><button id="top" aria-label="返回顶部">↑</button><script src="assets/app.js"></script></body></html>'''
(ROOT/'index.html').write_text(page, encoding='utf-8')
print('Built index.html, template.schema.json and examples/*.json')
