# 國中全科複習中心

國中國文、數學、地理、歷史、公民、理化與地科的分年級互動題庫 dashboard。

## 錯題兩區（單一資料來源）

- 題目只寫一次：`wrong-bank/<週次>.json`（如 `2026-W50.json`）＋章節重點 `wrong-bank/chapters.json`
- 執行 `python3 tools/build_wrong_bank.py` 會同時產生：
  - **週次區**：`weekly/<週次>.html`（當週上課檢討用）與 `weekly/index.html`（所有週次）
  - **累積區**：自動併入各科 `wrong-questions.html` 對應章節（國文併入國文錯題題庫 JSON）
- 累積頁中 `WRONG-BANK:START`～`END` 之間是自動產生的區塊，請勿手改

## 已上線題庫

- 國文｜跨七、八、九年級｜形音義比較
  - 書本單元 1–18（字表＋注釋、牛刀小試、綜合測驗，`chinese/xing-yin-yi/book-unit-XX.html`）
  - 86 個主題小單元（`chinese/xing-yin-yi/topic-<代碼>.html`）：依注音開頭分區，同聲旁、同音、意思相關的字放在一起；一字多音、一字多義依意思分組；最後一區是字音／字形／字義綜合、成語、語文常識、課文、閱讀與段考考古題
  - 小單元由 `python3 tools/build_xyy_topics.py` 產生，設定與新題在 `tools/xyy-topics/`。國文錯題更新後（先跑 `build_wrong_bank.py`）再跑一次，新錯題會自動歸到對應的小單元
  - 舊的 29 個小單元網址會自動轉到新的小單元
- 國文｜跨七、八、九年級｜語文常識（6 單元 340 題：詩詞中的季節、韻文常識、重要作家、歷代文學名著、會考基測題庫、搶鮮練習題；每區附重點整理）：`chinese/yuwen-changshi/`
- 國文｜國文錯題（855 題，依題型分類：字音、字形、字義・詞語、成語運用、語文常識・文法修辭、課文理解、閱讀理解；一列一題、一點作答）：`chinese/grade-7/first-midterm-wrong-questions.html`
- 英文｜115 年第二次模擬考（翰林，1～4 冊，43 題，附翻譯、逐項詳解與含圖錯題 DOCX；答案為本站自行解題）：`mock-exams/115/1-4/english-reading-hanlin.html`
- 社會｜113 年第一次模擬考（1～2 冊，54 題，附逐項詳解與含圖錯題 DOCX；答案為本站自行解題）：`mock-exams/113/1-2/social.html`
- 英文｜英文錯題，依單字、文法分類（4 題）：`english/wrong-questions.html`
- 英文｜英文複習講義 單字與文法（10 題，答案除第 18 題外為本站自行解題）：`english/practice/review-p4.html`
- 生物（自然）｜生物錯題，依章節概念分類（66 題，依章節分類）：`biology/wrong-questions.html`
- 地科｜地科錯題，依章節概念分類（16 題，5 章：太陽系、四季、月相、日食與月食、潮汐；每章附重點整理表，每題附引導提問與詳解）：`earth-science/wrong-questions.html`。地科章節頁的錯題由這一頁和 `chapter-data/earth-science/wrong-cards.html` 一起提供。
- 國中生物練習卷｜七年級各節、各章與全冊練習卷（15 份、284 題）：`biology/practice/index.html`；數學的在 `math/practice/index.html`。題目用 `chapter-data/<科>/chapters.json` 的 `practice` 接到章節頁。
- 國中地科練習卷｜九上第三次段考範圍（1 份、25 題）：`earth-science/practice/index.html`。
- 國中國文練習卷｜七上、九上第七至九課與八年級全冊（8 份、178 題）：`chinese/practice/index.html`。
- 歷史｜歷史錯題，依時代分章（51 題，6 章：先秦、秦漢、魏晉南北朝・隋唐、宋元、明清前期、清末；每章附重點整理與事件比較表）：`history/wrong-questions.html`
- 理化｜九上第二次段考（仁愛國中 113 上，35 題，依章節分 5 區，附引導解題與含圖錯題 DOCX）：`physics-chemistry/grade-9/second-midterm-renai113.html`
- 地科｜九上第二次段考（仁愛國中 113 上，50 題，依主題分 6 區，答案自行解出、非官方答案）：`earth-science/grade-9/second-midterm-renai113.html`
- 地理｜九上第二次段考（仁愛國中 113 上，40 題，依主題分 5 區，附引導解題與含圖錯題 DOCX）：`geography/grade-9/second-midterm-renai113.html`
- 歷史｜九上第二次段考（仁愛國中 113 上，40 題，依主題分 6 章，附重點整理表、原卷圖與含圖錯題 DOCX）：`history/grade-9/second-midterm-renai113.html`
- 地理｜九上第三次段考範圍練習卷（29 題，依主題分 4 區；原卷第 2、24 題附圖不完整，沒有收錄）：`geography/grade-9/third-midterm-range.html`
- 歷史｜九上第三次段考範圍練習卷（35 題，依主題分 6 區，附重點整理、引導解題、附圖與錯題 DOCX）：`history/grade-9/third-midterm-range.html`
- 公民｜公民錯題，依章節概念分類（84 題）：`civics/wrong-questions.html`

學生可在完成測驗後下載個人錯題、答案與詳解 DOCX（形音義每個小單元、書本單元的每一區做完後皆可下載；共用程式：`shared/mistake-docx.js`）。

## 模考頁加強功能（`mock-exams/mock-plus.js`、`mock-plus.css`）

- 目前用於 113 年一模 1～2 冊英語閱讀、聽力與社會（`mock-exams/113/1-2/`）：即時批改、作答紀錄、篩選未作答／答錯／★ 標記、重做錯題、錯題與標記 DOCX、句子朗讀、聽力音檔（整份連續播放）。
- 新的模考頁載入這兩個檔案與 `shared/mistake-docx.js`，再呼叫 `MockPlus.init({key,title,filename,tts})` 就能使用。

## 英語聽力頁（`mock-exams/listen.js`、`listen.css`、`listen-data/`）

- 用於 110～114 年模擬考的英語聽力：每題獨立播放、逐句字幕（跟著兩遍錄音亮起）、點句重播、0.75×／0.9×／1×、選完立即批改、答題關鍵／錯誤選項／易聽錯處／單字、★ 標記、錯題與標記 DOCX。
- 每份資料在 `listen-data/<key>.js`（`window.LISTEN`）：`lines` 是 `[說話者, 英文, 中譯, 開始秒, 結束秒]`，`off` 是第二遍比第一遍晚幾秒。音檔在各頁的 `audio/qNN.mp3`（單聲道 48 kbps）。
- 查單字：`listen-data/lexicon.js` 是單字表，`shared/vocab-hover.js` 顯示中譯、發音與字卡（字卡連到 GSATlevel456vocabulary 網站）。新增聽力頁時，要把新單字補進單字表。
- 113 年三模（1～5 冊）沒有原音檔，使用電腦合成語音；110 年第三次沒有題本，選項由本站編寫。
- 歷屆會考英聽與聽力模擬題的清單在 `catalog.json` 的 `listening`，由 `tools/build_mock_index.py` 產生到總覽頁。
