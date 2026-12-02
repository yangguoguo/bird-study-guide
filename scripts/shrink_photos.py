"""把已缓存的原图重采样成轻量缓存，供 build_guide.py --cache-dir 复用。

内嵌照片占单文件 HTML 体积的 95% 以上，压图片是唯一有效的瘦身手段：
网络版约 500–960px 的 medium 图 → 长边 560px、JPEG 质量 62，体积约降到 4 成，手机上肉眼差别很小。

用法：
  python3 scripts/shrink_photos.py guide.json --out-cache light-cache
  python3 scripts/build_guide.py guide.json --output-dir dist --cache-dir light-cache --suffix 轻量版
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys


def resample(src, dst, width, quality):
    if shutil.which('sips'):          # macOS 自带，无需依赖
        subprocess.run(['sips', '-Z', str(width), '-s', 'format', 'jpeg',
                        '-s', 'formatOptions', str(quality), str(src), '--out', str(dst)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return
    try:                              # 其他平台
        from PIL import Image
    except ImportError:
        sys.exit('非 macOS 环境需要 Pillow：pip install pillow')
    image = Image.open(src).convert('RGB')
    image.thumbnail((width, width))
    image.save(dst, 'JPEG', quality=quality, optimize=True, progressive=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('guide', type=Path)
    parser.add_argument('--out-cache', type=Path, required=True)
    parser.add_argument('--src-cache', type=Path, help='原图缓存，默认 guide.json 同级的 .bird-photo-cache')
    parser.add_argument('--width', type=int, default=560)
    parser.add_argument('--quality', type=int, default=62)
    args = parser.parse_args()

    guide = json.loads(args.guide.read_text())
    src_cache = args.src_cache or (args.guide.parent / '.bird-photo-cache')
    if not src_cache.exists() or not any(src_cache.iterdir()):
        sys.exit(f'{src_cache} 里没有照片。先正常构建一次（照片会写入该缓存），再跑本脚本。')
    args.out_cache.mkdir(parents=True, exist_ok=True)

    before = after = done = 0
    for bird in guide['birds']:
        name = hashlib.sha256(bird['photo']['url'].encode()).hexdigest()
        src, dst = src_cache / name, args.out_cache / name
        if not src.exists():
            continue
        if not dst.exists():
            resample(src, dst, args.width, args.quality)
        before += src.stat().st_size
        after += dst.stat().st_size
        done += 1
    if not done:
        sys.exit('没有可复用的缓存照片，先构建一次原始版本。')
    print(f'{done} 张：{before/1048576:.1f}MB → {after/1048576:.1f}MB（{args.width}px / q{args.quality}）')
    print('接着运行：')
    print(f'  python3 scripts/build_guide.py {args.guide} --output-dir dist '
          f'--cache-dir {args.out_cache} --suffix 轻量版')


if __name__ == '__main__':
    main()
