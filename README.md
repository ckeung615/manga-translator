# 漫畫對白翻譯工具（manga-translator）

將網上漫畫（例如 kingofshojo.com）一話入面嘅英文對白，直接改成書面語繁體中文，
輸出一個可以直接打開嘅 HTML 檔。

## 點用
1. 喺 claude.ai/code 開一個新 session，揀呢個 repo。
2. 貼連結，可以一條、幾條，或者一條加範圍：
   - `/translate-manga https://lagoonscans.com/star-embracing-swordmaster-chapter-149/`
   - `/translate-manga <連結1> <連結2> <連結3>`
   - `/translate-manga https://lagoonscans.com/star-embracing-swordmaster-chapter-149/ 149-152`
3. 唔使理佢，每做完一話就會即刻傳個 HTML 俾你，全部做完會有簡短總結。


## 注意
- 第一次用新網站，Claude 可能要你批准開放嗰個網站嘅網絡權限。
- 翻譯由 Claude 喺 session 入面做，唔使 API key。
- 一話大約 10–20 分鐘。

## 技術
`mt/fetch.py` 下載 → `mt/detect.py` 搵對話框 → Claude 寫 `translations.json` → `mt/render.py` 抹字、排字、出 HTML。
