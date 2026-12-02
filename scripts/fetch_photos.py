"""为 guide.json 里缺照片的鸟种抓 iNaturalist 许可实照，写回 photo 字段。

规则与 references/data-workflow.md 一致：只取精确匹配的物种、research 级观察、
许可在 cc0/cc-by/cc-by-sa/cc-by-nc/cc-by-nc-sa 内、取原图比例的 medium 尺寸，
保留 url / author / license / source / taxon 五要素。不用近似种或生成图顶替。

用法：
  python3 scripts/fetch_photos.py guide.json [--workers 4] [--only code1,code2]
"""
import argparse
import concurrent.futures
import json
from pathlib import Path
import queue
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

OK_LICENSES = ('cc0', 'cc-by', 'cc-by-sa', 'cc-by-nc', 'cc-by-nc-sa')
UA = 'bird-study-guide/1.0 (personal educational use)'


def clean_author(attribution):
    if not attribution:
        return ''
    text = re.sub(r'^\(\s*c\s*\)\s*|^©\s*', '', attribution.strip())
    text = re.sub(r',?\s*(some|no) rights reserved.*$', '', text, flags=re.I)
    return text.strip(' ,;') or attribution.strip()


def get_json(url, tries=3):
    last = None
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(request, timeout=40) as response:
                return json.loads(response.read().decode())
        except urllib.error.HTTPError as error:
            last = error
            if error.code == 429:
                time.sleep(10 * (attempt + 1))
            elif error.code >= 500:
                time.sleep(3)
            else:
                raise
        except Exception as error:      # SSL EOF、连接重置等网络抖动
            last = error
            time.sleep(2)
    raise last


def find_photo(scientific):
    query = ('https://api.inaturalist.org/v1/observations?taxon_name=%s&quality_grade=research'
             '&photos=true&photo_license=%s&per_page=8&order_by=votes'
             % (urllib.parse.quote(scientific), ','.join(OK_LICENSES)))
    for observation in get_json(query).get('results', []):
        for photo in observation.get('photos', []):
            license_code = (photo.get('license_code') or '')
            if license_code in OK_LICENSES and photo.get('url'):
                return {
                    'url': re.sub(r'/(square|thumb)\.', '/medium.', photo['url']),
                    'author': clean_author(photo.get('attribution')),
                    'license': license_code,
                    'source': 'https://www.inaturalist.org/observations/%s' % observation['id'],
                    'taxon': scientific,
                }
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('guide', type=Path)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--delay', type=float, default=0.85, help='每次请求后的全局间隔秒数')
    parser.add_argument('--only', help='只处理这些 code，逗号分隔')
    args = parser.parse_args()

    guide = json.loads(args.guide.read_text())
    only = set(args.only.split(',')) if args.only else None
    todo = [b for b in guide['birds']
            if not b.get('photo') and (only is None or b['code'] in only)]
    print(f'待抓取 {len(todo)} / {len(guide["birds"])}', flush=True)
    if not todo:
        return

    lock = threading.Lock()
    tasks = queue.Queue()
    for bird in todo:
        tasks.put(bird)
    stats = {'done': 0, 'miss': 0}

    def worker():
        while True:
            try:
                bird = tasks.get_nowait()
            except queue.Empty:
                return
            try:
                photo = find_photo(bird['scientific'])
            except Exception as error:
                photo = None
                with lock:
                    print(f'  失败 {bird["name"]}：{error}', flush=True)
            with lock:
                if photo:
                    bird['photo'] = photo
                else:
                    stats['miss'] += 1
                stats['done'] += 1
                if stats['done'] % 20 == 0:
                    args.guide.write_text(json.dumps(guide, ensure_ascii=False, indent=1))
                    print(f'  进度 {stats["done"]}/{len(todo)}', flush=True)
            time.sleep(args.delay)

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(max(1, args.workers))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    args.guide.write_text(json.dumps(guide, ensure_ascii=False, indent=1))
    missing = [b['name'] for b in todo if not b.get('photo')]
    print(f'完成：{len(todo) - stats["miss"]}/{len(todo)} 有照片；仍缺 {len(missing)}：{"、".join(missing) or "无"}')
    if missing:
        print('缺照片的条目需人工核对分类或换来源，不要用近似种顶替；构建脚本会因此报错。')
        sys.exit(1)


if __name__ == '__main__':
    main()
