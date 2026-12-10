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
2. Process jobs oldest first, at most 4 per run. For each job:
   a. `update` it to {status: "working", note: "翻譯緊"} (pin if_version).
   b. Follow `.claude/skills/translate-manga/SKILL.md` for that one URL (batch mode, names file,
      書面語). If download fails: update {status: "failed", note: "<原因，用廣東話一句>"} and continue.
   c. `python3 -m mt.finish <wd> "<作品名>_第N話_中文"`, then `python3 -m mt.shelf <wd>`.
   d. Upload the listed webp files with `Artifact` (url above, asset: true, file_paths ≤ 25 per call,
      paths relative to the repo root), in order; collect the returned ids in order.
   e. `set` chapters/<slug> (slug like `sesm-150`: short series code + number) with series (Chinese
      series name, e.g. 擁星劍聖), num, title ("<series> 第N話"), url, created (Date.now ms), pages.
   f. `update` the job: {status: "done", chapterId, title, note: "<一句廣東話：有咩唔完美>"}.
3. Commit nothing unless the tool code changed; if `names/*.json` gained names, commit and push them.
