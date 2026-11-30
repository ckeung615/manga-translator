---
name: translate-manga
description: Translate the dialogue in a web manga/manhwa chapter into Cantonese-style Traditional Chinese directly on the images, and return one self-contained HTML file. Use when the user pastes a chapter link and asks to translate it (e.g. "翻譯呢話", "/translate-manga <url>").
---

# Translate a manga chapter (link → translated HTML)

The user is a Hong Kong Cantonese speaker. Reply to them in Cantonese. Translations use
written Cantonese (佢哋、喺、嘅、咗、唔、冇) in Traditional Chinese, natural spoken tone.

Work dir: `$SCRATCH/<slug>` (use the session scratchpad). Run all commands from the repo root.

## 0. Setup (once per session)
```
pip install -q -r requirements.txt
fc-list :lang=zh | grep -q . || apt-get install -y fonts-wqy-zenhei
```
If the site or its image CDN is blocked by the network policy (curl `CONNECT tunnel failed, 403`),
add the exact host(s) to the environment allowlist (get_environment → update_environment), then retry.

## 1. Download
`python3 -m mt.fetch <url> <wd>` — saves `img/NNN.*` and `meta.json`. Check the count looks right
(first/last images are often scan-group ads; leave them alone).

## 2. Detect + review sheets
`python3 -m mt.detect <wd>` — writes `review/pages_NN.jpg` (3 pages side-by-side, labelled `#page`)
and `review/bubbles_NN.jpg` (each candidate bubble labelled `id (pPAGE)`).

1. Read every `pages_NN.jpg` in order to understand the story, who speaks, names, and to notice
   text that is NOT in a white bubble (narration over art, glowing text, dark bubbles).
   Images get evicted from context after ~20 reads: write notes to `<wd>/notes.txt` as you go.
2. Read every `bubbles_NN.jpg`. Ignore ids that contain no English text (art false positives).

## 3. Write `<wd>/translations.json`
Format is documented at the top of `mt/render.py`. Key rules:
- `bubbles`: id → string. If one detected white region holds two separate speech balloons
  (stacked top-to-bottom), give a list with one string per balloon, top first.
- A sentence split across several bubbles: translate each part so it reads naturally in order.
- `sfx`: ids of shout / sound-effect bubbles (big bold text, e.g. 啊啊啊！ 咳！).
- Keep names consistent across chapters; put transliterations in `notes.txt`.
- Korean/hand-drawn SFX in the art: leave untouched.
- Text not in a white bubble → `manual` ops. Use `python3 -m mt.ruler <wd> <page> [y0 y1]` to get
  page-relative coordinates, then pick: `cover` (dark bubble / text on plain dark background),
  `erase_bright` (white/glowing text over busy art), `bubble` (white bubble whose text could not be
  erased cleanly), `flatten` (ghost text left in a gradient bubble).

## 4. Render and check
`python3 -m mt.render <wd> <output.html>` — also writes `<wd>/out/NNN.jpg`.
Make QA strips of the translated pages (5 pages side by side) and look at ALL pages that had text.
Fix: leftover English, text overflowing the bubble, wrong bubble split, unreadable colour. Re-render.

## 5. Deliver
Copy the HTML to the user-visible working directory as `<作品名>_第N話_中文.html` and send it with
SendUserFile (display: attach). Tell the user in Cantonese, briefly, anything imperfect.
