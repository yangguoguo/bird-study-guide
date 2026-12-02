"""Build a portable bird study HTML from normalized, audited project input."""
import argparse
import base64
import concurrent.futures
import hashlib
import html
import json
import os
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('input', type=Path)
parser.add_argument('--output-dir', required=True, type=Path)
parser.add_argument('--overrides', type=Path)
parser.add_argument('--online-photos', action='store_true')
parser.add_argument('--cache-dir', type=Path,
                    help='照片缓存目录，默认输入文件同级的 .bird-photo-cache；可指向预压缩过的缓存做轻量版')
parser.add_argument('--workers', type=int, default=4, help='照片下载并发数，默认 4')
parser.add_argument('--suffix', default='离线版',
                    help='产物后缀，默认“离线版”；做轻量版时传“轻量版”')
args = parser.parse_args()
assets = Path(__file__).resolve().parent.parent / 'assets'
data = json.loads(args.input.read_text())
for field in ('guideId', 'title', 'place', 'sourceNote', 'regions', 'birds'):
    if field not in data:
        raise ValueError(f'缺少字段：{field}')
if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,63}', data['guideId']):
    raise ValueError('guideId 仅使用小写英文、数字和连字符，最长64字符')
if not isinstance(data['regions'], list) or any(not isinstance(a,str) for a in data['regions']):
    raise ValueError('regions 必须是字符串数组')
if not isinstance(data['birds'], list) or not data['birds']:
    raise ValueError('birds 必须是非空数组')
if len(set(data['regions'])) != len(data['regions']) or '全部' in data['regions']:
    raise ValueError('regions 不可重复或包含保留标签“全部”')
seen_available = data.get('seenListAvailable', True)
override_path = args.overrides or args.input.parent / 'seen-overrides.json'
overrides = json.loads(override_path.read_text()) if override_path.exists() else {}
licenses = {'cc0','cc-by','cc-by-sa','cc-by-nc','cc-by-nc-sa','cc-by-nd','cc-by-nc-nd'}
codes = set()
for bird in data['birds']:
    for field in ('code','name','scientific','taxonOrder','isNew','photo','url'):
        if field not in bird:
            raise ValueError(f'鸟种缺少字段 {field}: {bird.get("name", "?")}')
    code = bird['code']
    if not re.fullmatch(r'[a-z0-9]{1,30}',code) or code in codes:
        raise ValueError(f'鸟种代码无效或重复：{code}')
    codes.add(code)
    if isinstance(bird['taxonOrder'],bool) or not isinstance(bird['taxonOrder'],(int,float)) or not 0 < bird['taxonOrder'] < float('inf'):
        raise ValueError(f'无效分类序号：{code}')
    if type(bird['isNew']) is not bool:
        raise ValueError(f'isNew 必须是布尔：{code}')
    if overrides.get(code,{}).get('seen') is True:
        bird['isNew'] = False
    bird.setdefault('areas', [])
    bird.setdefault('records', [])
    bird.setdefault('supplement', False)
    if any(area not in data['regions'] for area in bird['areas']):
        raise ValueError(f'区域不在 regions 中：{code}')
    for record in bird['records']:
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}(?:[ T].*)?', record.get('date','')) or not re.fullmatch(r'L\d+', record.get('locId','')) or not record.get('site'):
            raise ValueError(f'日期或公开鸟点记录格式无效：{code}')
    link = urllib.parse.urlparse(bird['url'])
    if link.scheme!='https' or link.hostname not in {'ebird.org','www.ebird.org'} or not re.fullmatch(r'/species/[a-z0-9]+',link.path):
        raise ValueError(f'需要准确 eBird 鸟种链接：{code}')
    photo = bird['photo']
    if not isinstance(photo,dict) or any(not photo.get(k) for k in ('url','author','license','source','taxon')):
        raise ValueError(f'缺少照片或署名元数据：{code}')
    if photo['license'].lower() not in licenses:
        raise ValueError(f'照片许可需人工检查：{code}')
    if urllib.parse.urlparse(photo['source']).scheme!='https':
        raise ValueError(f'照片来源应为 HTTPS：{code}')

data['birds'].sort(key=lambda bird: bird['taxonOrder'])
data['newCount'] = sum(b['isNew'] for b in data['birds'])
data['newSupplementCount'] = sum(b['isNew'] and b['supplement'] for b in data['birds'])
args.output_dir.mkdir(parents=True, exist_ok=True)
cache = args.cache_dir or (args.input.parent / '.bird-photo-cache')
if not args.online_photos:
    cache.mkdir(parents=True, exist_ok=True)


def fetch(url, code):
    """下载照片：失败重试，并给出代理/缓存的排查提示。"""
    last = None
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers={'User-Agent':'BirdStudyGuide/1.0 personal educational use'})
            with urllib.request.urlopen(request, timeout=60) as response:
                if not response.headers.get('Content-Type','').startswith('image/'):
                    raise ValueError(f'返回的不是照片：{code}')
                return response.read(25_000_001)
        except ValueError:
            raise
        except Exception as error:  # 网络层失败统一重试
            last = error
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f'照片下载失败：{code}（{last}）。'
                       '若本机 DNS 被代理接管为 fake-IP，请设置 HTTPS_PROXY=http://127.0.0.1:<port> 后重跑，'
                       '或先把该图放进缓存目录离线构建。')


def embed(bird):
    photo = bird['photo']
    parsed = urllib.parse.urlparse(photo['url'])
    if parsed.scheme!='https':
        raise ValueError(f'照片下载需要 HTTPS：{bird["code"]}')
    if args.online_photos:
        return
    cached = cache / hashlib.sha256(photo['url'].encode()).hexdigest()
    if not cached.exists():
        raw = fetch(photo['url'], bird['code'])
        if len(raw) > 25_000_000:
            raise ValueError(f'照片过大：{bird["code"]}')
        cached.write_bytes(raw)
    raw = cached.read_bytes()
    if raw.startswith(b'\xff\xd8'):
        mime = 'image/jpeg'
    elif raw.startswith(b'\x89PNG\r\n\x1a\n'):
        mime = 'image/png'
    elif raw.startswith(b'RIFF') and raw[8:12]==b'WEBP':
        mime = 'image/webp'
    else:
        raise ValueError(f'无法识别照片格式：{bird["code"]}')
    photo['url'] = f'data:{mime};base64,' + base64.b64encode(raw).decode()


with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as executor:
    list(executor.map(embed, data['birds']))
page = (assets/'index.html').read_text()
values = {'TITLE':data['title'], 'PLACE':data['place'], 'HEADING':data.get('heading','认识下一只鸟。'), 'INTRO':data.get('intro','出发前，先熟悉它们的模样。')}
for key,value in values.items():
    page = page.replace('{{'+key+'}}',html.escape(value))
script = (assets/'app.js').read_text()
if not seen_available:
    script = script.replace('newOnly=true','newOnly=false')
    script += "\n$('new-only').checked=false;$('new-only').disabled=true;document.querySelector('.new-toggle span').textContent='未提供已见清单，当前展示完整图鉴';\n"
page = page.replace('<link rel="stylesheet" href="style.css">','<style>'+(assets/'style.css').read_text()+'</style>')
payload = json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<','\\u003c')
page = page.replace('<script src="data.js"></script>','<script>window.BIRD_DATA='+payload+';</script>')
page = page.replace('<script src="app.js"></script>','<script>'+script.replace('</script','<\\/script')+'</script>')
if args.online_photos:
    page = page.replace('照片内嵌的离线版无需联网浏览','本版照片需要联网；鸟种数据与筛选可离线使用')
name = re.sub(r'[/\\\x00-\x1f:*?"<>|]','-',data['title'])
label = '联网照片版' if args.online_photos else args.suffix
file = args.output_dir / f'{name}-{label}.html'
file.write_text(page)
guide = args.output_dir / (name + ('' if label in ('离线版','联网照片版') else f'-{label}') + '-手机说明.txt')
guide.write_text(f'''{data['title']}

把HTML保存到手机后，用支持JavaScript的本地HTML浏览器打开；不需要电脑开机。
iPhone“文件”和微信预览可能只显示静态内容；筛选无反应时需换支持交互的查看器。
照片{'需要联网加载' if args.online_photos else '已内嵌，可离线浏览'}；eBird和照片来源等外部链接需要联网。
完整图鉴{len(data['birds'])}个条目，未见候选{data['newCount'] if seen_available else '未判断'}个。
{data['sourceNote']}

标记只保存在当前浏览器与文件位置，不自动跨设备同步；换应用、移动文件或清理数据可能无法读取。定期导出进度，在同一图鉴导入。部分文件查看器不支持存储或下载。
照片保留原作者与许可，用途受各图片许可约束；默认用于个人非商业预习。
''')
archive = args.output_dir / (name + ('' if label in ('离线版','联网照片版') else f'-{label}') + '-手机包.zip')
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as package:
    for entry in (file,guide):
        package.write(entry,entry.name)
print(json.dumps({'total':len(data['birds']),'newCount':data['newCount'] if seen_available else None,'newSupplementCount':data['newSupplementCount'] if seen_available else None,'html':str(file),'htmlMB':round(file.stat().st_size/1024/1024,1),'zip':str(archive)},ensure_ascii=False))
