# 漫畫對白翻譯工具（manga-translator）

將網上漫畫（例如 kingofshojo.com）一話入面嘅英文對白，直接改成書面語繁體中文，
輸出一個可以直接打開嘅 HTML 檔。

## 點用
1. 喺 claude.ai/code 開一個新 session，揀呢個 repo。
2. 貼條漫畫連結，例如：
   `/translate-manga https://kingofshojo.com/star-embracing-swordmaster-chapter-149/`
   或者直接講「幫我翻譯呢話 <連結>」。
3. 等 Claude 做完，佢會俾返一個 `.html` 檔，用瀏覽器打開就睇得。

## 注意
- 第一次用新網站，Claude 可能要你批准開放嗰個網站嘅網絡權限。
- 翻譯由 Claude 喺 session 入面做，唔使 API key。
- 一話大約 10–20 分鐘。

## 技術
`mt/fetch.py` 下載 → `mt/detect.py` 搵對話框 → Claude 寫 `translations.json` → `mt/render.py` 抹字、排字、出 HTML。
