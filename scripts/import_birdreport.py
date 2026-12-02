"""把中国观鸟记录中心（birdreport.cn）导出的鸟种清单并入已有 guide.json。

导出文件只证明“这些鸟近期在该区域出现过”，通常没有逐条日期与鸟点，因此补充条目
records 留空、areas 留空（只在“全部”里出现），并在 taxonomyNote 里写明来源与记录次数。

用法：
  python3 scripts/import_birdreport.py guide.json 鸟种清单导出.xlsx \
      --seen-codes inputs/seen-snapshot.json
"""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import urllib.request

# 记录中心仍在用、eBird 已并种或改名的条目：{记录中心中文名: (eBird code, 说明)}
ALIAS = {
    '斑腰燕': ('y00621', 'eBird 已将斑腰燕并入金腰燕（Cecropis daurica）'),
    '绿鹭': ('strher1', None),
}


def read_export(path):
    """读 xlsx 或 csv，返回 [{'cn','sci','count'}]；列名缺失时按记录中心默认列序。"""
    rows = []
    if path.suffix.lower() in ('.xlsx', '.xlsm'):
        import openpyxl
        sheet = openpyxl.load_workbook(path, data_only=True).worksheets[0]
        table = list(sheet.iter_rows(values_only=True))
    else:
        import csv
        with path.open(encoding='utf-8-sig', newline='') as fh:
            table = [tuple(r) for r in csv.reader(fh)]
    if not table:
        return rows
    header = [str(c or '').strip() for c in table[0]]
    rules = {                       # 字段: [(关键词, 分数)]，取分数最高的列
        'cn': [('中文名', 3), ('物种名', 3), ('鸟种名称', 3), ('鸟种', 1)],
        'sci': [('拉丁学名', 3), ('学名', 3), ('拉丁名', 3), ('scientific', 3)],
        'count': [('记录次数', 3), ('次数', 2), ('笔数', 2), ('记录数', 2)],
    }
    blocked = ('编号', '序号', 'id', '英文')
    index = {}
    for field, keys in rules.items():
        best, score = None, 0
        for i, title in enumerate(header):
            low = title.lower()
            if any(word in low for word in blocked):
                continue
            for keyword, weight in keys:
                if keyword in title and weight > score:
                    best, score = i, weight
        if best is not None:
            index[field] = best
    if 'cn' not in index:                 # 没有可识别表头：沿用记录中心默认列序
        index = {'cn': 1, 'sci': 2, 'count': 6}
    for row in table[1:]:
        def cell(key):
            i = index.get(key)
            return '' if i is None or i >= len(row) else str(row[i] or '').strip()
        cn = cell('cn')
        if not cn or cn.lower() == 'undefined':
            continue
        count = re.sub(r'\D', '', cell('count'))
        rows.append({'cn': cn, 'sci': cell('sci'), 'count': int(count) if count else None})
    return rows


def load_taxonomy(cache, key):
    if cache.exists():
        return json.loads(cache.read_text())
    if not key:
        sys.exit('缺少 eBird 分类缓存，且找不到 API Key（EBIRD_API_KEY 或 ~/.config/ebird/api_key）')
    request = urllib.request.Request(
        'https://api.ebird.org/v2/ref/taxonomy/ebird?fmt=json&locale=zh_SIM&cat=species',
        headers={'X-eBirdApiToken': key})
    with urllib.request.urlopen(request, timeout=90) as response:
        data = json.loads(response.read().decode())
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(data, ensure_ascii=False))
    return data


def read_seen(path):
    data = json.loads(Path(path).read_text())
    codes = data.get('codes') if isinstance(data, dict) else data
    if not isinstance(codes, list):
        sys.exit('已见清单格式应为 speciesCode 数组，或含 codes 字段的对象')
    return {str(c) for c in codes}


def api_key():
    key = os.environ.get('EBIRD_API_KEY')
    if key:
        return key.strip()
    local = Path.home() / '.config/ebird/api_key'
    return local.read_text().strip() if local.exists() else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('guide', type=Path)
    parser.add_argument('export', type=Path, help='记录中心导出的 xlsx / csv')
    parser.add_argument('--seen-codes', type=Path,
                        help='个人已见 speciesCode 清单（json 数组或含 codes 的对象）；缺失时不改动 isNew')
    parser.add_argument('--taxonomy-cache', type=Path,
                        default=Path('.ebird-taxonomy-cache.json'), help='分类缓存路径')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()

    guide = json.loads(args.guide.read_text())
    existing = {b['code']: b for b in guide['birds']}
    taxonomy = load_taxonomy(args.taxonomy_cache, api_key())
    by_code = {t['speciesCode']: t for t in taxonomy}
    by_sci = {t['sciName'].lower(): t for t in taxonomy}
    by_cn = {t['comName']: t for t in taxonomy}
    norm = lambda s: re.sub(r'[\s\-\u2010-\u2015()（）]', '', s.lower())
    by_scinorm = {norm(t['sciName']): t for t in taxonomy}
    by_cnnorm = {norm(t['comName']): t for t in taxonomy}

    seen = read_seen(args.seen_codes) if args.seen_codes else None
    rows = read_export(args.export)
    matched, unmatched, covered, added = [], [], [], []
    for row in rows:
        taxon, note = None, None
        if row['cn'] in ALIAS:
            code, note = ALIAS[row['cn']]
            taxon = by_code.get(code)
        taxon = taxon or by_cn.get(row['cn']) or by_sci.get(row['sci'].lower()) \
            or by_cnnorm.get(norm(row['cn'])) or by_scinorm.get(norm(row['sci']))
        if not taxon:
            unmatched.append(row)
            continue
        matched.append((row, taxon))
        if taxon['speciesCode'] in existing:
            covered.append(taxon['comName'])
            continue
        entry = {
            'code': taxon['speciesCode'],
            'name': taxon['comName'],
            'scientific': taxon['sciName'],
            'taxonOrder': taxon['taxonOrder'],
            'isNew': (taxon['speciesCode'] not in seen) if seen is not None else False,
            'areas': [],
            'records': [],
            'source': '观鸟记录中心补充',
            'supplement': True,
            'taxonomyNote': (f"观鸟记录中心近 30 天记录 {row['count']} 次" if row['count'] else '仅见于观鸟记录中心清单')
                             + ('；' + note if note else '')
                             + '；导出不含逐条日期与鸟点。',
            'url': f"https://ebird.org/species/{taxon['speciesCode']}?siteLanguage=zh_CN",
            'photo': None,           # 由 fetch_photos 补齐后再构建
        }
        existing[entry['code']] = entry
        added.append(entry)

    print(f'导出条目 {len(rows)}；匹配 eBird {len(matched)}；已覆盖 {len(covered)}；补充 {len(added)}；未匹配 {len(unmatched)}')
    for item in unmatched:
        print(f'  未匹配（需人工核对）：{item["cn"]} {item["sci"]}')
    for entry in added:
        print(f'  补：{entry["name"]} {entry["scientific"]}')
    if args.dry_run:
        return
    guide['birds'] = sorted(existing.values(), key=lambda b: b['taxonOrder'])
    note = ('观鸟记录中心补充：用户提供的鸟种导出，与 eBird 近期记录比对后未出现的物种作为补充条目，'
            '卡片标“观鸟记录中心补充”；导出不含鸟点，故只在“全部”中出现，不含逐条日期。')
    if '观鸟记录中心补充' not in guide.get('sourceNote', ''):
        guide['sourceNote'] = guide.get('sourceNote', '') + note
    args.guide.write_text(json.dumps(guide, ensure_ascii=False, indent=1))
    print(f'已写入 {args.guide}，共 {len(guide["birds"])} 条；补充条目照片需补齐后再运行 build_guide.py')


if __name__ == '__main__':
    main()
