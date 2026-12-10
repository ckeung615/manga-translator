---
name: translate-manga
description: (Accepts one or several chapter links, or a link plus a range like '149-152'.) Translate the dialogue in a web manga/manhwa chapter into standard written Traditional Chinese directly on the images, and return one self-contained HTML file. Use when the user pastes a chapter link and asks to translate it (e.g. "翻譯呢話", "/translate-manga <url>").
---

# Translate a manga chapter (link → translated HTML)

The user is a Hong Kong Cantonese speaker. Reply to them in Cantonese, but TRANSLATE into
standard written Chinese (書面語) in Traditional characters — NOT Cantonese (no 佢哋、喺、嘅、咗、唔、冇).
Natural, fluent novel/manhwa style, e.g. 「他們究竟在哪裡？」「不准後退！」.

Work dir: `$SCRATCH/<slug>` (use the session scratchpad). Run all commands from the repo root.

## 0. Setup (once per session)
```
pip install -q -r requirements.txt
command -v tesseract >/dev/null || apt-get install -y tesseract-ocr || (apt-get update && apt-get install -y tesseract-ocr)
fc-list :lang=zh | grep -q . || apt-get install -y fonts-wqy-zenhei
```
If the site or its image CDN is blocked by the network policy (curl `CONNECT tunnel failed, 403`),
add the exact host(s) to the environment allowlist (get_environment → update_environment), then retry.

## Batch mode (default — use this even for one link)
The user may paste one link, several links, one link plus a range ("149到152", "149-152"), or a
series CATALOG page (e.g. https://kingofshojo.com/manga/<series>/) plus a range ("140到145").
Do NOT ask questions; work through every chapter and deliver each as soon as it is done.
1. `python3 -m mt.batch $SCRATCH/batch <url> [<url> ...]` (or `<url> --to 152` for a range).
   Lines: `READY <slug> <wd> ...` per chapter, `FAIL <url> <reason>` (blocked site → allowlist the
   host via get_environment/update_environment and rerun that URL; 404 → tell the user it is not out
   yet; Cloudflare "Just a moment" → tell the user it cannot be downloaded, suggest kingofshojo/lagoonscans).
   It waits for the off-bubble scans at the end (`SCAN DONE`); start reading as soon as READY appears
   (run it in the background).
2. For each READY chapter in order: follow steps 1–3 of the fast path below (bubble sheets → write
   translations.json; then `<wd>/scan.txt` for text outside bubbles → `manual` ops).
3. `python3 -m mt.finish <wd> "<作品名>_第N話_中文"` → prints `OUTPUT <path>`. Look at `review/qa.jpg`
   once, fix, rerun finish once. Send the OUTPUT file with SendUserFile right away, then go to the
   next chapter.
4. At the end, one short Cantonese summary per chapter (what happened, anything imperfect).

## Fast path (aim: a few minutes per chapter)
Run these back to back, then do the reading:
```
python3 -m mt.fetch <url> <wd> && python3 -m mt.detect <wd>
python3 -m mt.scan <wd>     # run in the background while you read; lists English text outside bubbles
```
1. Read `review/bubbles_NN.jpg` (each candidate labelled `id (pPAGE yY)`). This is the dialogue.
   Write translations straight into `<wd>/translations.json` as you go (append after every sheet),
   so nothing is lost when old images leave context. Skip ids with no English (art).
2. Read `review/overview_NN.jpg` (low-res strips) only to spot big text outside bubbles
   (titles, glowing narration, dark bubbles). Use the `mt.scan` output for their rects; only open
   `mt.ruler` when scan missed one.
3. If chapters N and N±1 of the same series look identical (same scenes), say so to the user:
   scan groups sometimes number the same raw chapter differently.
4. `python3 -m mt.render <wd> <out.html> && python3 -m mt.qa <wd>` — QA prints the bubbles that still
   have leftover ink and writes `review/qa.jpg` with only those plus every manual op. Look at that
   one image, fix (`hard_clean`, a `manual` op, or a shorter translation), re-render once. Done.

Do NOT make your own per-page QA strips; `mt.qa` replaces that.

## 1. Download
`python3 -m mt.fetch <url> <wd>` — saves `img/NNN.*` and `meta.json`. Check the count looks right
(first/last images are often scan-group ads; leave them alone).

## 2. Detect + review sheets
`python3 -m mt.detect <wd>` — writes `review/overview_NN.jpg` (low-res strips, `#page yY`) and
`review/bubbles_NN.jpg` (each candidate bubble labelled `id (pPAGE yY)`). See the fast path above.

## 3. Write `<wd>/translations.json`
Format is documented at the top of `mt/render.py`. Key rules:
- `bubbles`: id → string. If one detected white region holds two separate speech balloons
  (stacked top-to-bottom), give a list with one string per balloon, top first.
- A sentence split across several bubbles: translate each part so it reads naturally in order.
- `sfx`: ids of shout / sound-effect bubbles (big bold text, e.g. 啊啊啊！ 咳！).
- Works for ANY series. NEW SERIES (no `names/<series-slug>.json` yet) — do this BEFORE translating:
  1. Official title: `python3 -m mt.webtoon search "<English title>"` (official = not /canvas/).
     The 繁中 edition usually has the SAME url slug under /zh-hant/; find it with
     `python3 -m mt.webtoon search "<Chinese guess>"` or WebSearch "<English title> webtoons.com zh-hant".
     Use the 繁中 title if it exists, else the English official title, else translate.
  2. Official names: `python3 -m mt.webtoon episode zh-hant <title_no> <ep> $SCRATCH/wt-<slug>-<ep>` for
     episodes 1–3 (main cast) and one recent free episode near the chapter being translated; read
     only the bubble sheets, note every name (people, places, houses, skills). Max ~4 episodes.
  3. Write `names/<series-slug>.json` with `series.zh` and the names (`official: true` for ones seen
     in the 繁中 edition; others translated, `official: false`). Commit + push; in the worker, also
     republish it to the bookshelf `tool/` path.
  If the series is not on LINE WEBTOON at all, say so in names file `_note` and translate names.
- Character / place names: if `names/<series-slug>.json` exists, ALWAYS use its `zh` names (official
  LINE WEBTOON 繁中 names where `official: true`). New names: check the official Traditional Chinese
  edition on LINE WEBTOON (www.webtoons.com/zh-hant, images on webtoon-phinf.pstatic.net) by running
  `mt.detect` on an episode where the character appears and reading its bubble sheets; add them to the
  file. If not found, transliterate and add with `official: false`.
- Korean/hand-drawn SFX in the art: leave untouched.
- Text not in a white bubble → `manual` ops. Use `python3 -m mt.ruler <wd> <page> [y0 y1]` to get
  page-relative coordinates, then pick: `cover` (dark bubble / text on plain dark background),
  `erase_bright` (white/glowing text over busy art), `bubble` (white bubble whose text could not be
  erased cleanly), `flatten` (ghost text left in a gradient bubble).

## 4. Render and check
`python3 -m mt.render <wd> <output.html>` — also writes `<wd>/out/NNN.jpg`.
Then `python3 -m mt.qa <wd>` and look at `review/qa.jpg` only. Fix and re-render once.

## 5. Deliver
Copy the HTML to the user-visible working directory as `<作品名>_第N話_中文.html` and send it with
SendUserFile (display: attach). Tell the user in Cantonese, briefly, anything imperfect.
