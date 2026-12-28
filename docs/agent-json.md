# 給助理和程式讀的資料：`data/agent.json`、`data/series/<k>.json`

由 `pipeline/next/agent.py` 在每次部署時產生，跟網站一起上線，不進程式庫。內容全部來自網站上看得到的判讀和圖；不含運營資料（回覆、長文、選圖、發文紀錄）。

- 線上：`https://daybreak.aronlab.dev/data/agent.json`、`https://daybreak.aronlab.dev/data/series/<k>.json`
- 本機（不上網）：先 `python3 pipeline/sdata.py`、`python3 pipeline/next/build.py`，再 `python3 pipeline/next/agent.py --out <資料夾>`，檔案在 `<資料夾>/data/`

`v` 只在欄位改名或刪除時加 1，新增欄位不加。讀的人碰到不認得的欄位要略過。測試：`tests/test_agent.py`。

## agent.json

| 欄位 | 內容 |
|---|---|
| `v` `date` `updated` `edition` `close` `chg` | 版本、資料日（UTC 收盤那天）、產生時間（UTC）、期數、收盤價、日漲跌 % |
| `complete` | `false`＝新數字已到、當天判讀還沒寫好；這時 `watch` `changes` `findings` `events` 是空的 |
| `headline` `summary` `stance.label` | `{zh, en}` |
| `lean.s` `lean.m` `lean.l` | 短／中／長線：`dir`（`up` 偏多、`down` 偏空、`neu` 中性）、`since`、`counts{up,down,neu}`（圖表張數；研究庫不算）、`questions{up,down,neu}`（問同一件事的圖併成一件後的件數，和摘要裡的一致；2026-12-28 起） |
| `watch[]` | 轉折點：`label` `value` `side` `basis` `note`。`side: "above"`＝價位在收盤上面，等收盤站上；`"below"`＝在下面，等收盤跌破 |
| `changes` `findings` `events` | `{zh:[…], en:[…]}`，元素同 `data/notes.json` |
| `prev_date` | `prev_lean` 是哪一天的 |
| `pages[]` `series_url` | 頁面代號對照、數列檔網址樣板 |
| `charts[]` | 每張圖一筆，見下 |

`charts[]`：`k` 代號、`zh` `en` 圖名、`page`、`section{zh,en}`、`lab`（研究庫，不列入張數）、`horizon`（`s` `m` `l`）、`lean`、`prev_lean`、`flipped`（這一期剛翻）、`strength`（1–3，越大越強；`null` 沒有分級）、`odds`（過去讀數像現在這樣之後：`days` 幾天後、`up` 上漲 %、`normal` 平常 %、`cases` 段數、`tested` 是不是夠多次；沒測的是 `null`）、`view`（看法）、`why`（理由）、`changes_if`（什麼情況會改）、`now{v,text,date,f,label}`、`prev{v,text,date}`、`also[]`（同一張圖其他檢視的讀數，多一個 `view`，例如 MVRV 估值帶的「MVRV 比值」）、`names[]`、`search`（口語叫法，一串字，比對用）、`src`、`url`、`url_en`、`series`（有沒有數列檔）。

- 念給人聽用 `text`（已經照圖上的寫法排好單位）；`f` 是網站內部的格式代號，不用解讀。
- `now.v` 是 `null` 時讀數是文字（例如「熊市」），看 `text`。
- `now.date` 可能比 `date` 早（來源還沒更新）。

## data/series/<k>.json

`{v, k, zh, en, date, url, f, view, main, others, views}`。`main` 是卡片大數字那條線：`{label{zh,en}, f, points:[["2026-12-26", 值], …]}`；`others` 同形狀，價格線也在裡面。`view` 和 `views[]` 只有可切換檢視的圖才有，`views[]` 每個是 `{view, main, others}`。

- `points` 由舊到新。小時圖的日期帶時間（`2026-12-26T23:00`，UTC）；一週一筆的圖用那一週結束的日子，可能晚於 `date`。
- 較早的點會抽稀，也有不是每天更新的來源。要「前一天」「30 天前」請找日期，不要數第幾個。
