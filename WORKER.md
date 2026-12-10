# Bookshelf worker (run by the hourly scheduled task)

Bookshelf artifact: https://claude.ai/artifact/T7dFt1fTBMM3RK6VgUL7nQ
Database collections:
- `jobs/<id>`: {url, from?, to?, status: queued|working|done|failed, note, created, title?, chapterId?}
- `chapters/<chapterId>`: {series, num, title, url, created (ms), pages: [asset ids in reading order]}

Steps (do not ask the user anything; nobody is watching):
1. `ArtifactData` query `jobs` where status == "queued" (and status == "working" with `created`
   older than 3 hours — a previous run died). If none: stop immediately, no other work.
   A job whose `url` is a series catalog page has `from`/`to`: first expand it with
   `python3 -m mt.catalog <url> <from> <to>` into one new `jobs` doc per chapter (status queued),
   then mark the catalog job done with note "已拆成 N 話" (and list missing chapters in the note).
2. Process ONLY ONE chapter job per run (the oldest queued one) — the user wants multi-chapter
   requests spread out at one chapter per hour. (A single chapter added alone is translated at once
   by the main Claude session via the page's comment wake-up.) For each job:
   a. `update` it to {status: "working", note: "翻譯緊"} (pin if_version).
   b. Any series/site may appear. If the site's host is blocked by the network (curl 403 "CONNECT
      tunnel failed") this session cannot change the allowlist: mark the job failed with note
      "網站未開放：<host>，請叫 Claude 喺對話加入允許名單" and continue.
   b1. NEW series (no names/<series-slug>.json): first do the "NEW SERIES" steps in SKILL.md
       (official title + names from LINE WEBTOON), then translate.
   b2. Follow `.claude/skills/translate-manga/SKILL.md` for that one URL (batch mode, names file,
      書面語). If download fails: update {status: "failed", note: "<原因，用廣東話一句>"} and continue.
   c. `python3 -m mt.finish <wd> "<作品名>_第N話_中文"`, then `python3 -m mt.shelf <wd>`.
   d. Upload the listed webp files with `Artifact` (url above, asset: true, file_paths ≤ 25 per call,
      paths relative to the repo root), in order; collect the returned ids in order.
   e. `set` chapters/<slug> (slug = `<series-slug>-<n>`, e.g. `star-embracing-swordmaster-150`) with
      series (the series' Chinese title — official LINE WEBTOON 繁中 title if it exists, see SKILL.md;
      use the SAME string for every chapter of a series so the shelf groups them), num, title ("<series> 第N話"), url, created (Date.now ms), pages.
   e2. Series cover (once per series): if `series/<seriesId>` has no `cover`, find the series'
      catalog page (the job's catalog url, or the "all chapters"/series link on the chapter page),
      `python3 -m mt.catalog <catalog_url> --cover output/covers/<seriesId>.jpg`, upload it as an asset,
      and `set` series/<seriesId> {name: <series>, cover: <asset id>, catalog: <catalog_url>}.
   f. `update` the job: {status: "done", chapterId, title, note: "<一句廣東話：有咩唔完美>"}.
3. Commit nothing unless the tool code changed; if `names/*.json` gained names, commit and push them.
