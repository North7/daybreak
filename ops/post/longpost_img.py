"""長貼文配圖：把幾張（已標註的）網站圖表截圖疊成一張直式圖，每張上方標紅色「圖1、圖2…」，對應內文；底部破曉頁尾。
2026-12-03 起長文預設拆開：LP_SPLIT=1 輸出 <輸出>-1.png、-2.png…（每張一圖、原解析度），longposts.json 的 images 依序列出。
原因：拼成一張長圖，電腦上點開會整張縮到螢幕高度，字很小、也不好放大（使用者 12/03）。多圖格子在時間軸會裁掉一點，點開就是單張全尺寸。
usage（倉庫根目錄）: LP_SPLIT=1 python3 ops/post/longpost_img.py <輸出.png> <字型資料夾> <圖1.png> [<圖2.png> ...]
不設 LP_SPLIT 時照舊合成一張直式圖（只剩單張圖或特別需要時用）。
英文長貼文：前面加 LP_TAG='Chart ' 讓標籤變成「Chart 1」
每張圖自動加淡水印 Daybreak＋@aronlabX（lpchart.watermark；lpchart 畫的已經有就跳過）；LP_WM=0 關掉。"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'pipeline'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import share_card as SC

out, fonts, *panels = sys.argv[1:]
Fn = SC.fonts(fonts); RED, INK, INK3, LINE = '#FF3B1F', '#F2F0EA', '#9C978E', '#3A3936'
import lpchart as L   # 2026-12-07 使用者：「給我發出的圖上都加淡淡的水印」→ Daybreak＋@aronlabX；lpchart 畫的圖已經帶（PNG 註記 wm=1），截圖這類在這裡補
def _load(p):
    im = Image.open(p); has = im.info.get('wm') == '1'; im = im.convert('RGB')
    return im if has or os.environ.get('LP_WM') == '0' else L.watermark(im)
ims = [_load(p) for p in panels]
bg = ims[0].getpixel((ims[0].width // 2, 30))
P, TAG, GAP, TOP, FOOT = 72, 60, 64, 56, 140
if len(ims) == 1: TAG = -14   # 2026-11-06：只有一張圖（短貼文）就不標「圖1」
if os.environ.get('LP_SPLIT') and len(ims) > 1:   # 2026-12-03 使用者：「拼接長圖，電腦打開後其實很難看清」「也不方便放大」→ 每張圖分開出（<輸出>-1.png、-2.png…），保留「圖N」標籤、原解析度不縮半；圖本身已有 Daybreak 頁尾
    base = out[:-4] if out.endswith('.png') else out; outs = []
    for n, im in enumerate(ims, 1):
        cw, ch = im.width + 2 * P, TOP + TAG + 14 + im.height + P
        c = Image.new('RGB', (cw, ch), bg); cd = ImageDraw.Draw(c)
        tf = Fn['cjk'](34, 900); t = f"{os.environ.get('LP_TAG', '圖')}{n}"; tw = cd.textlength(t, font=tf)
        cd.rounded_rectangle([P, TOP, P + tw + 40, TOP + TAG], radius=TAG / 2, fill=RED)
        cd.text((P + 20 + tw / 2, TOP + TAG / 2), t, font=tf, fill='#FFFFFF', anchor='mm')
        c.paste(im, (P, TOP + TAG + 14)); o = '%s-%d.png' % (base, n); c.save(o, optimize=True); outs.append(o)
        print('wrote', o, c.size)
    sys.exit(0)
W = max(i.width for i in ims) + 2 * P
H = TOP + sum(TAG + 14 + i.height for i in ims) + GAP * (len(ims) - 1) + 40 + FOOT
img = Image.new('RGB', (W, H), bg); d = ImageDraw.Draw(img)
y = TOP; tf = Fn['cjk'](34, 900)
for n, im in enumerate(ims, 1):
    if len(ims) > 1:
        t = f"{os.environ.get('LP_TAG', '圖')}{n}"; tw = d.textlength(t, font=tf)   # 英文版：LP_TAG='Chart '
        d.rounded_rectangle([P, y, P + tw + 40, y + TAG], radius=TAG / 2, fill=RED)
        d.text((P + 20 + tw / 2, y + TAG / 2), t, font=tf, fill='#FFFFFF', anchor='mm')
    y += TAG + 14; img.paste(im, (P, y)); y += im.height + GAP
fy = H - 70; d.line([P, fy - 52, W - P, fy - 52], fill=LINE, width=2)
d.arc([P, fy - 26, P + 52, fy + 26], 180, 360, fill=RED, width=8); d.line([P - 8, fy, P + 60, fy], fill=INK, width=8)
d.text((P + 84, fy), 'DAYBREAK', font=Fn['cjk'](38, 900), fill=INK, anchor='lm')
d.text((P + 84 + d.textlength('DAYBREAK', font=Fn['cjk'](38, 900)) + 28, fy), 'daybreak.aronlab.dev', font=Fn['mono'](34), fill=INK3, anchor='lm')   # 2026-11-12 使用者買了長期網域，圖底都加網址
d.text((W - P, fy), 'X @aronlabX', font=Fn['mono'](34), fill=INK3, anchor='rm')
img.resize((W // 2, H // 2), Image.LANCZOS).save(out, optimize=True); print('wrote', out, (W // 2, H // 2), round(W / H, 2))
