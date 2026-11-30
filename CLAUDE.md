# manga-translator

Tool for translating web-comic chapters into standard written Traditional Chinese (書面語), typeset directly on the
images, output as one self-contained HTML file.

The owner speaks Cantonese (Hong Kong); always reply in Cantonese. When they paste a chapter link,
follow `.claude/skills/translate-manga/SKILL.md` (also available as `/translate-manga <url>`).

Pipeline: `mt/fetch.py` (download) → `mt/detect.py` (stitch + find bubbles + review sheets) →
Claude reads the sheets and writes `translations.json` → `mt/render.py` (erase + typeset + HTML).
Translation is done by Claude in the session; no API key is needed.
