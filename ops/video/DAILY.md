# 每天的日報短片

2026-12-17 使用者規定：「以後每天的日報文，要配影片，而不是圖」。

- 影片就是當天那支短片，講的事和日報一樣。
- 中文日報發 X 時配這支影片；英文版照舊配英文分享圖。
- 影片做好、推上去之後，發文小幫手會自動把中文日報的配圖換成影片。
- 影片還沒好時，小幫手先放分享圖當備用，並提示「影片還在做」。

## 什麼時候做

- 產品的排程大約台北 08:27 把當天的日報推到 main，`data/x_post.json` 的 `date` 會換成最新收盤日。
- 排程任務 `daybreak-daily-video` 每天 08:35 開始，等 x_post.json 換成新的一期才動手。
- 目標是 09:15 前推上去。

## 步驟

工作資料夾是 `daybreak-ops`。它和網站是同一個倉庫的另一份 clone，開工前先確認在 `main`：別的 session 會切分支，不是 main 就停下來回報。

```bash
cd ~/Documents/Claude\ Code/daybreak-ops && git branch --show-current && git pull -q --rebase origin main
D=2026-12-16   # x_post.json 的 date（收盤日）
mkdir -p ops/video/out/$D
uv run --quiet --python 3.12 python ops/video/daily_data.py . ops/video/out/$D/data.json
```

### 1. 先讀規則和更正，再寫稿

- `daybreak-ops-private/ops/brand/site-new.md` 最上面幾則、`references.md` 最後幾則：網站對引用的更正。例如「搬移待核對」的卡不表態、浮虧金額不能比倍數。
- 只放資訊：
  - 不放出場框架：觸發條數、賣出價位階梯、200 日避險線、「今天不動」這類動作結論。`daily_data.py` 已經把 notes 的 `exit` 模組拿掉。
  - 轉折價位（notes.watch）可以講，那是資訊。
- 用語：
  - 比例一律說「百分之二十」，不說「兩成」。
  - 不用出場、進場、抄底這類交易用語。
  - 語氣冷靜，恐慌日不要再加讓人恐慌的話。
- 畫面、字幕、旁白都不寫「長文」「日報」「運營」這類內部用詞（2026-12-17 使用者）。右上角用預設的「MM/DD 收盤 · 數據整理」。
- 數字照抄：所有數字只能來自 `x_post.json`、`data.json`（網站同一期），不自己重算、不加網站沒有的數字。
- 長期持有者單日虧損很大時，先看 `pipeline/coc_cache/lth_blocks.json` 有多少是少數大額批次，照實說，不講成很多老手恐慌賣。

### 2. 稿子 `ops/video/out/$D/lines.json`

主軸照日報的順序：標題 → 摘要（短線／長線／轉折點）→ 今天的變化 → 接下來看的價位。

一天一支，要全面：今天的變化裡每一段主要的事都要帶到，但每段只講一個重點。

| 場 | 內容 | 旁白長度 |
|---|---|---|
| 0 | 封面／開場：x_post 第一行的標題，用問句或一句話收 | 40–70 字 |
| 1 | 今天的判斷：短線、長線兩行的意思 | 60–90 字 |
| 2–5 | 今天的變化：一段一場，挑最重要的 3–4 段 | 每場 60–100 字 |
| 6 | 轉折價位：notes.watch 三個價位各是什麼意思 | 60–90 字 |
| 7 | 片尾：問觀眾一句和當天有關的問題，並說「純看數據，不是買賣建議」 | 20–40 字 |

- 全片旁白 600–850 字，影片大約 90–130 秒，一定要在 180 秒以內。
- 格式和 `lines_1208.json` 一樣：
  - `notes`：導演說明，照抄 1208。
  - `base`：每場秒數，大約是字數 ÷ 8。
  - `lines`：旁白。
  - `caps`、`caps_en`：每場 3–6 句字幕，中英一一對應。
- 唸數字的經驗：
  - 五位數的價格唸成「四萬七千三」這種整數就好，畫面上照樣寫精確的 47,269。
  - 「買權／賣權」容易唸反，改說「買下跌保險」「押漲的選擇權」。
  - 年份容易唸錯，改說「明年」「去年」。
  - 「分八階」容易唸成「分批階」，改說「分八次」。

### 3. 分鏡 `ops/video/out/$D/scenes.json`

`{"chrome": 選填, "scenes": [...]}`，場數和 lines 一樣。

每場的欄位：
- `kicker`：小標
- `kc`：顏色，可用 red、up、gold、blue、purp、grey、ink2，也可以直接寫色碼
- `headline`：大標，`hsize` 可調大小，預設 70
- `sub`：英文副標
- `blocks`：圖塊，由上往下排到字幕上方，用 `h` 調相對高度

特殊的兩場：
- 第一場加 `"cover": true`：寫 `title`（每行是 `[[字, 顏色, 大小], ...]`）、`box`（紅底那句）、`en`、`blocks`。
  - 封面就是第一格，t=0 就要全部畫好。
- 最後一場用 `"outro": true`：`question` 寫三行（金色問句、白色問句、小字），`sources` 列資料來源。

圖塊（`type`）：

| 類型 | 用來畫什麼 | 欄位 |
|---|---|---|
| `candles` | K 線＋虛線價位 | `from`（日期）、`levels`：`[{v, label, color}]` |
| `bars` | 橫條比較，有正有負會自動從中間畫 | `title`、`rows`：`[{label, e, v, color, text}]` |
| `tiles` | 1–4 個數字格 | `items`：`[{z, e, big, unit, color, note}]` |
| `levels` | 價位梯，可以畫區間 | `title`、`cur`：`{v, label}`、`levels`：`[{v, label, color, band}]` |
| `rows` | 一行一張卡，適合摘要三行和行事曆 | `items`：`[{tag, color, title, e, note, edge}]` |
| `line` | 折線，資料從 data.json 或網站資料取 | `title`、`points`：`[[日期, 值], ...]`、`refs`、`color`、`last` |
| `quote` | 一句話卡 | `text`（字串或多行）、`color`、`e` |

每個圖塊和項目都可以用 `at`（秒，以 base 為準）控制出現時間，讓畫面跟著旁白走。

### 4. 配音、檢查、出片

```bash
cd ops/video
TTS_MODEL=gemini-3.8-flash-lite-tts TTS_ENGINE=gemini TTS_TEMPO=1.4 uv run --quiet --python 3.12 --with numpy --with imageio-ffmpeg python make_audio.py out/$D/audio Charon out/$D/lines.json
```

- **配音**（2026-12-17 使用者：聲音要和 1 BTC 那支差不多，不要忽高忽低）：
  - 用 1 BTC 那支的設定：gemini-3.8-flash-lite-tts、Charon、TEMPO 1.4，整支一次錄完，不設 `TTS_CHUNKS`。分次錄每段音高會跳（12/16 分四次：145→162→178→142 Hz），聽起來像換人。
  - 錄完跑 `python voice_pitch.py out/$D/audio`：中位數約 130 Hz（1 BTC 是 132），每 12 秒一段的值在 110–160 之間起伏是正常語氣；整體偏高超過 10% 就重錄。
  - 額度每個模型每天 10 次，台北約 16:00 重置。lite 用完才改 gemini-3.8-flash-tts（TEMPO 1.3），再不行才用 gemini-3.1-flash-tts-preview（偏高，跳得多）；用了備用模型要在通知裡講。
  - 一次錄完如果模型自己多講話或漏句（轉寫對不上稿子），才退回分兩次錄（`TTS_CHUNKS=5,4` 這種），兩次的音高要量過再用。
- **轉寫檢查**：至少用兩個模型轉寫，對照稿子。

  ```bash
  uv run --quiet --python 3.12 --with imageio-ffmpeg python -I tx_check.py out/$D/audio /tmp gemini-3.8-flash
  ```

  - 第二個模型從 gemini-3.7-flash、gemini-3.6-flash、gemini-3.5-flash、gemini-3.5-flash-lite 挑。429 會印出是每分鐘還是每天的額度；每天的用完就換下一個。
  - 「淨賣」容易唸成「淨買」，改說「賣出」「賣掉」（12/17）。
  - 兩個模型都聽成一樣的錯（數字、買／賣、年份），就改說法重錄那一組。
- **畫面檢查**：在每場最後 0.5 秒各取一格，拼成總覽圖逐張看。

  ```bash
  uv run --quiet --python 3.12 --with numpy --with pillow --with imageio-ffmpeg python make_daily.py out/$D ~/.claude/daybreak-fonts /tmp/f --audio out/$D/audio --frames <秒,秒,...>
  ```

  - 要看的問題：字疊在一起、超出面板、豆腐字（中文用 cjk、數字用 num）、留白太大。
- **出片**：

  ```bash
  uv run --quiet --python 3.12 --with numpy --with pillow --with imageio-ffmpeg python make_daily.py out/$D ~/.claude/daybreak-fonts out/$D/daybreak-short-$D.mp4 --audio out/$D/audio
  ```

  - 封面另存成 `-cover.png`，就是第一格。
  - 片長要在 180 秒以內，音量約 −14 LUFS。

### 5. 推上去

```bash
uv run --quiet --python 3.12 --with imageio-ffmpeg python publish_daily.py ~/Documents/Claude\ Code/daybreak-ops $D out/$D/daybreak-short-$D.mp4 <edition>
```

- 影片傳到 Release `daily-video`（只留 7 天），再推 `data/daily_video.json`。這個檔案不觸發整站部署，小幫手從 `/ops-live/` 即時讀。
- 另外寫 `out/$D/daybreak-short-$D.txt`，放 YouTube Shorts 的標題、說明、標籤，格式照 `out/1208/`。
- 做完用推播通知使用者：「No.0xx 日報影片好了，小幫手已換上」，附片長。
- 做不完（額度、資料不對）也要通知，說卡在哪一步；小幫手會繼續用分享圖。
- 影片檔和 out/ 都不進程式庫。腳本有改才 commit，訊息結尾帶 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`。
