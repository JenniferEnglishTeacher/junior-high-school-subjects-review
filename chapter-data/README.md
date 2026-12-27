# 各科章節頁：製作步驟

每一節一頁，順序固定：影片（依觀看次數）→ 重點整理 → 會考歷屆試題＋錯題。生物（`chapter-data/biology/`）是完成的範例，照著抄格式。

**每科只改自己的檔案**：`chapter-data/<科>/` 和 `chapters/<科>/`。科目代號：`chinese english math geography history civics biology physics-chemistry earth-science`。
不要改 `tools/build_chapters.py`、`shared/chapter.*`、`chapters/index.html`、首頁；需要新功能先找做樣板的對話串。`chapters/<科>/` 是產生出來的，不要手改。首頁入口已經有了，各科的 `summary.json` 一上線，`chapters/index.html` 會自動顯示。

## 檔案

| 檔案 | 內容 |
|---|---|
| `chapters.json` | 科目設定（顏色、頻道、題庫路徑）、`groups`（章）、`chapters`（節） |
| `videos.json` | `{"節代號": ["YouTube 影片 id", ...]}`，順序不拘，產生時自動依觀看次數排 |
| `notes/<節代號>.md` | 重點整理 |
| `guides.json`（可省略） | 引導解題：`{"會考題號或錯題 id": [["提問",["選項1","選項2"],正確選項從0起算,"答錯提示","這一步的結論"],...]}` |
| `verified.json` | `--verify` 自動產生，不要手改 |

`chapters.json` 的節：`no` 編號、`title`、`kw` 搜尋關鍵字、`past` 會考題號（`"113-9"`）、`wrong` 錯題 id、`mock` 模擬考題（`"113/1-4/science#q12"`）、`links` `[{"t","u","d"}]`、`review: true` 是段考／會考總複習頁、`chapters` 總複習頁的範圍。同一題可以放在兩節。
外層：`past` 是題庫資料夾（自然科 `science/huikao-past`、社會科 `social/huikao-past`、`math/huikao-past`、`chinese/huikao-past`；英文沒有，改用 `mock`），`past_cats` 是這科的分類，沒分到的題目產生時會列出來；`past_skip` 放分類錯誤、不屬於本科的題號。國文錯題要加 `"wrong_type": "chinese"`，id 寫 `群組id` 或 `群組id#序號`。

## 步驟

1. `pip install yt-dlp beautifulsoup4 lxml pillow`
2. **找影片**：27 個頻道的完整清單已經抓好，在 `chapter-data/youtube/<代號>.json`（`t` 標題、`v` 約略觀看次數、`s` 秒數、`pl` 播放清單；`read_at` 是讀取日期），代號對照 `channels.json`。直接用標題和播放清單比對章節，不必再上 YouTube 搜尋。只選標題或播放清單看得出是這一節的影片；`v` 是 null 的多半是一分鐘短片，不放。整回的段考直播放在總複習頁。要重抓：`python3 tools/yt_catalog.py <代號>`。
   - YouTube 的影片頁（`/watch`）在這個環境會被擋下要求驗證，不要嘗試繞過；頻道頁、播放清單、搜尋結果頁和 oEmbed 可以正常讀。
   - 少數標題會變成英文翻譯；`--verify` 會從 oEmbed 取回原標題。
3. **會考題分章**：題目是圖片。`python3 tools/past_contact_sheet.py science 理化 /tmp/sheets` 會拼成大圖，看圖後把題號填進 `past`。（國文題庫是文字，直接讀 `bank.json`。）
4. **錯題分章**：讀 `<科>/wrong-questions.html` 的 `article.card`（id、標題、題目），填進 `wrong`。
5. **寫重點整理**：越多表格和圖越好，內容自己寫，不要抄課本或講義。可以用 `@include` 放入本站既有的「會考總複習」小節和圖。
6. `python3 tools/build_chapters.py <科> --verify`，把列出的缺漏處理完（沒有影片的節，頁面會自動寫明目前找不到，不要硬湊）。
7. 用瀏覽器看幾頁（電腦和手機寬度），再 `git pull --rebase origin main` 後推上 main。

數學、理化的計算題要有一步一步的提示：錯題原本就有的會自動帶過來，會考計算題請寫進 `guides.json`。

## 重點整理的寫法

```
# 小節標題（自動編號）
## 小標
| 項目 | 甲 | 乙 |            表格，第一列是表頭；每列欄數要相同，格子裡不能有 |
| 名稱 | … | … |
- 條列        1. 編號條列
**粗體**  ==螢光==
! 易錯提醒     ? 記法或例子     = 公式
~ 1895 | 馬關條約            時間軸，連續寫多行
@flow 甲 → 乙 → 丙            流程
@cycle 圖名::甲 → 乙／第二行 → 丙     循環圖（3～10 個）
@bars 圖名::甲:78%,乙:21%     長條圖
@pyramid 圖名::頂層|中層|底層
@include biology/huikao-review/c04.html#s2    放入既有頁面某個 id 的內容
<svg …>…</svg>              直接寫 HTML 或 SVG，到空白行為止（中間不能有空行）。SVG 放在 <figure class="fig"> 裡，顏色用 var(--c0) 淡、var(--c1) 主色、var(--c2) 深
```

網站是公開的：不放學生姓名，不放受著作權保護的講義內容（只放連結）。

## 數學的 6 段版面（`"layout": "math6"`）

數學章節頁依 Jennifer 指定的順序：① 觀看次數最多的 `video_top` 部影片 → ② 概念講解（`notes/`）→ ③ PPT（節的 `ppt`：`[{"t","u","d"}]`，連到講師的總複習互動網頁，只放連結）→ ④ 會考歷屆試題 → ⑤ 模擬考試題 → ⑥ 題庫練習卷（節的 `practice`：`"g7a-2-2#q3"`，題目來自外層 `practice` 指定的 `math/practice/`，同一題出現在多份卷只放一次）→ 錯題。選擇題可批改，非選擇題和題組附答案與解析。沒有 `layout` 的科目照舊。

其他科也可以接練習卷：外層加 `"practice": "<科>/practice"`，節加 `practice` 題號，題目會放在會考題、錯題和模擬考之後，不必改用 `math6`。

## 練習卷計算題的引導解題

新增的數學、理化計算題都要有一步一步的提示（Jennifer，2026-12-27）。在 `chapter-data/<科>/guides.json` 加 `"g7a-ch1-a#q2": [[提問, [選項…], 正解索引, 提示, 這一步的算式], …]`，執行 `python3 tools/add_practice_guides.py <科>`（放進 `<科>/practice/` 各卷），再執行 `python3 tools/build_chapters.py <科>`（章節頁）。非選擇題和題組也會顯示。

## 段考卷、總複習卷

整份段考卷的網頁（例如 `civics/grade-9/second-midterm-renai113.html`）也要編入章節頁：`chapters.json` 外層加 `"exams": {"<網頁路徑>": "考卷名稱"}`，節加 `"exam": ["<網頁路徑>#q3"]`。沒分到章節的題目，產生頁面時會列出來。所有練習卷和段考卷都要編入對應章節，各科都一樣（Jennifer，2026-12-27）。
