# -*- coding: utf-8 -*-
"""對外圖片的淡水印 Daybreak＋@aronlabX（2026-12-07 使用者：「給我發出的圖上都加淡淡的水印」，兩種樣張裡選了這一種；7% 說「看不清」）。
規格和 ops/post/lpchart.py 的 watermark() 一樣（長文、回覆配圖用那一份），這裡給 picks.py 用（日報分享圖 share_card.py 不加：使用者 12/07「上面主要是文字，加水印太花」），字型資料夾由 --fonts 傳進來：
- 放圖中間偏下（高度 55%），只放一個，不斜著鋪滿。
- Daybreak：Archivo 粗體（wght 900、wdth 100；12/07 使用者「字體是不是可以粗一點」，原本軸寫反成最細），字高＝寬度 7.5%，不透明度 16%。
- @aronlabX：JetBrains Mono 粗體（wght 800），字高＝寬度 2.6%，不透明度 26%，在 Daybreak 下面、間隔寬度 4.2%。
- 深底用米白 #F2F0EA，淺底用 #0B0B0C；疊在截圖上面（behind=False）的不透明度再乘 0.8。
網站頁面本身不加。"""
import os
from PIL import Image, ImageDraw, ImageFont

WM_A, WM_A2 = 0.16, 0.26


def _fonts(d, W):
    a = ImageFont.truetype(os.path.join(d, 'Archivo[wdth,wght].ttf'), max(12, int(W * 0.075))); a.set_variation_by_axes([900, 100])   # 這支字型的軸順序是 [字重, 字寬]
    b = ImageFont.truetype(os.path.join(d, 'JetBrainsMono[wght].ttf'), max(10, int(W * 0.026))); b.set_variation_by_axes([800])
    return a, b


def watermark(im, fonts_dir, behind=False, cy=0.55):
    """在 im（RGB，原地改）中間畫水印。behind=True：畫在只有底色的畫布上，之後的線和字會蓋過去；False：蓋在完成的圖（截圖）上面，淡一點。"""
    W, H = im.size; x, y = W // 2, int(H * cy)
    box = im.crop((x - W // 6, y - H // 10, x + W // 6, y + H // 10)).convert('L').resize((1, 1)).getpixel((0, 0))
    ink = (11, 11, 12) if box > 140 else (242, 240, 234)
    f = 1 if behind else 0.8
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); g = ImageDraw.Draw(lay); fa, fb = _fonts(fonts_dir, W)
    g.text((x, y), 'Daybreak', font=fa, fill=ink + (int(255 * WM_A * f),), anchor='ms')
    g.text((x, y + int(W * 0.042)), '@aronlabX', font=fb, fill=ink + (int(255 * WM_A2 * f),), anchor='mm')
    im.paste(Image.alpha_composite(im.convert('RGBA'), lay).convert('RGB'))
    return im


def pnginfo():
    """存檔時帶 wm=1 的 PNG 註記：ops/post/longpost_img.py 看到就不再補一次水印"""
    from PIL.PngImagePlugin import PngInfo
    i = PngInfo(); i.add_text('wm', '1'); return i
