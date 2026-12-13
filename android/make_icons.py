# -*- coding: utf-8 -*-
"""用用户给的鱼罐头图生成启动图标（旧式 + Android 8 自适应图标）"""
import os
from PIL import Image, ImageDraw, ImageFilter

SRC = r'.\icon-src.jpg'
OUT = r'.\app\res'
CREAM = (247, 243, 236, 255)
EDGE = (230, 223, 209, 255)

LEGACY = {'mdpi': 48, 'hdpi': 72, 'xhdpi': 96, 'xxhdpi': 144, 'xxxhdpi': 192}
FOREGROUND = {'mdpi': 108, 'hdpi': 162, 'xhdpi': 216, 'xxhdpi': 324, 'xxxhdpi': 432}


def cut_white(img, thresh=24):
    """把四角连通的白色挖成透明"""
    rgba = img.convert('RGBA')
    for seed in ((0, 0), (rgba.width - 1, 0), (0, rgba.height - 1), (rgba.width - 1, rgba.height - 1)):
        ImageDraw.floodfill(rgba, seed, (0, 0, 0, 0), thresh=thresh)
    return rgba


def drop_shadow(img):
    """投影和罐体不连通，从罐体内部向外泛洪，只保留罐体那一块"""
    from collections import deque
    w, h = img.size
    px = img.load()
    solid = [[px[x, y][3] > 24 for x in range(w)] for y in range(h)]
    seed = None
    for y in range(h // 3, h // 2):
        for x in range(w // 3, 2 * w // 3):
            if solid[y][x]:
                seed = (x, y)
                break
        if seed:
            break
    if not seed:
        return img
    seen = [[False] * w for _ in range(h)]
    q = deque([seed])
    seen[seed[1]][seed[0]] = True
    while q:
        x, y = q.popleft()
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < w and 0 <= ny < h and not seen[ny][nx] and solid[ny][nx]:
                seen[ny][nx] = True
                q.append((nx, ny))
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    op = out.load()
    for y in range(h):
        row = seen[y]
        for x in range(w):
            if row[x]:
                op[x, y] = px[x, y]
    return out


def tight(img, pad_ratio=0.02):
    box = img.split()[-1].getbbox()
    if not box:
        return img
    x0, y0, x1, y1 = box
    pad = int(max(x1 - x0, y1 - y0) * pad_ratio)
    return img.crop((max(0, x0 - pad), max(0, y0 - pad), min(img.width, x1 + pad), min(img.height, y1 + pad)))


def fit(img, box):
    w, h = img.size
    s = min(box / w, box / h)
    return img.resize((max(1, int(w * s)), max(1, int(h * s))), Image.LANCZOS)


src = Image.open(SRC).convert('RGB')
fg = tight(drop_shadow(cut_white(src)), 0.01)
print('foreground source', fg.size)

# 旧式图标：奶白圆角底 + 罐体
for dpi, size in LEGACY.items():
    d = os.path.join(OUT, 'mipmap-' + dpi)
    os.makedirs(d, exist_ok=True)
    s = size * 4
    tile = Image.new('RGBA', (s, s), CREAM)
    draw = ImageDraw.Draw(tile)
    draw.rounded_rectangle([1, 1, s - 2, s - 2], radius=int(s * 0.20),
                           outline=EDGE, width=max(1, int(s * 0.008)))
    mask = Image.new('L', (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.20), fill=255)
    tile.putalpha(mask)
    can = fit(fg, int(s * 0.78))
    tile.alpha_composite(can, ((s - can.width) // 2, (s - can.height) // 2))
    tile.resize((size, size), Image.LANCZOS).save(os.path.join(d, 'ic_launcher.png'))
    print('legacy', dpi, size)

# 自适应图标前景：透明底 + 罐体
for dpi, size in FOREGROUND.items():
    d = os.path.join(OUT, 'mipmap-' + dpi)
    os.makedirs(d, exist_ok=True)
    s = size * 4
    canvas = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    can = fit(fg, int(s * 0.70))
    canvas.alpha_composite(can, ((s - can.width) // 2, (s - can.height) // 2))
    canvas.resize((size, size), Image.LANCZOS).save(os.path.join(d, 'ic_launcher_fg.png'))
    print('foreground', dpi, size)

anydpi = os.path.join(OUT, 'mipmap-anydpi-v26')
os.makedirs(anydpi, exist_ok=True)
xml = '''<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/icon_bg" />
    <foreground android:drawable="@mipmap/ic_launcher_fg" />
</adaptive-icon>
'''
open(os.path.join(anydpi, 'ic_launcher.xml'), 'w', encoding='utf-8').write(xml)

# 预览三种遮罩
prev = Image.new('RGBA', (3 * 240 + 40, 260), (216, 210, 198, 255))
for i, (radius, scale) in enumerate([(0.20, 0.84), (1.0, 0.70), (0.30, 0.70)]):
    s = 192
    tile = Image.new('RGBA', (s, s), CREAM)
    can = fit(fg, int(s * scale))
    tile.alpha_composite(can, ((s - can.width) // 2, (s - can.height) // 2))
    mask = Image.new('L', (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * radius), fill=255)
    tile.putalpha(mask)
    prev.alpha_composite(tile, (20 + i * 240, 34))
prev.convert('RGB').save(os.path.join(r'.', 'icon-preview.png'))
print('preview written')
