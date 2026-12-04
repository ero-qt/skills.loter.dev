# Examples

Texts in the voice this skill asks for. They follow the shapes of real approved texts with the project details swapped out. The repo always decides the shape (templates, relation lines, casing), and the voice stays the same.

## Issue

Title: `CSV import fails on files with a byte order mark`

````markdown
`import_csv` fails on CSV files that start with a UTF-8 byte order mark. Excel adds one when you save as "CSV UTF-8", so most files people export from it hit this.

The reader opens the file as plain UTF-8 and then checks that the first header matches a known column. The BOM ends up in front of the first header, so the check fails even though only 3 invisible bytes are different. Here's the start of a file Excel 16.80 wrote, before and after I removed the BOM by hand:

```
before: ef bb bf 6e 61 6d 65 2c 65 6d 61 69 6c
after:  6e 61 6d 65 2c 65 6d 61 69 6c
```

The header check rejects it here:

https://github.com/owner/project/blob/1a2b3c4/src/import.py#L42

Files saved as plain "CSV" import fine, since Excel only adds the BOM for the UTF-8 option.

Opening the file with `utf-8-sig` would strip the BOM before the header check runs, and it reads files without a BOM the same as before.
````

## PR bodies

The reviewer knows from the title what the PR does, so the body only has what the diff doesn't show, plus a short intro when it has a table, a bullet list or `###` parts. Each of these has a different build.

A reason and a doubt:

Title: `Retry uploads on HTTP 503 (#58)`

```markdown
Closes #58.

The storage host answers 503 for a few seconds during its nightly restart and the sync job died on the first one. Retries 3 times, 2, 4 and 8 seconds apart. Not sure 3 is enough, I've only seen restarts up to 10 seconds and I don't have logs from before March.
```

1 line:

Title: `Read the config from XDG_CONFIG_HOME on Linux (#71)`

```markdown
Closes #71. Still falls back to `~/.config` when it isn't set.
```

Pasted results:

Title: `Stream rows instead of loading the whole sheet`

```markdown
Big sheets ran the 2 GB runner out of memory. Reads 1000 rows at a time now.

`bench/read.py` on my laptop, median of 3 runs:

| File | Rows | Time before | Time after | Memory before | Memory after |
|---|---|---|---|---|---|
| `small.xlsx` | 2,000 | 0.4 s | 0.4 s | 38 MB | 31 MB |
| `orders.xlsx` | 180,000 | 21 s | 17 s | 1.9 GB | 64 MB |
| `export.xlsx` | 1,100,000 | out of memory | 104 s | n/a | 70 MB |
```

Separate changes:

Title: `Tidy up the release workflow`

```markdown
Gets the release workflow ready for the 2.0 tag. The 1.9 run waited an hour in the queue before it failed. Every push to `main` also started a publish job.

- pin the actions to commit hashes
- drop the macOS 12 runner, GitHub retired it
- upload the checksum file next to the binaries
- run the publish job only on tags
```

Subject left out:

Title: `Move the CLI into its own crate`

```markdown
Moving it out so the library builds without `clap`. Only file moves and the new `Cargo.toml`, so `git diff -M` shows it cleanly.

---

Depends on #45.
```

A refactor, without a word about what it's good for:

Title: `Split the exporters out of cli.py`

```markdown
Only moves and the new imports. First commit is the bare `git mv`.
```

## Composed and typed

The same content both ways: first as a paragraph out of a paper, then as the person who did the work would type it.

Composed:

```markdown
Adds a `--since` option to the `log` command, which allows users to limit the output to recent entries. The option accepts both absolute dates and relative durations, making it flexible for a variety of workflows.
```

Typed:

```markdown
Closes #90.

Takes a date or a duration like `2d`, parsed the same way git parses `--since`. Haven't decided if `--until` should come with it.
```

Composed:

```markdown
Loads plugins lazily, which significantly improves startup performance. Cold start went from 1.8 s to 0.6 s, warm start went from 0.9 s to 0.3 s, and memory use dropped from 210 MB to 140 MB. All tests pass and CI is green.
```

Typed:

```markdown
Plugins load on first use now instead of all at startup. The editor took almost 2 seconds to open with 40 plugins installed.

| | Before | After |
|---|---|---|
| Cold start | 1.8 s | 0.6 s |
| Warm start | 0.9 s | 0.3 s |
| Memory | 210 MB | 140 MB |
```

A label where the intro belongs, then the same body with an intro:

```markdown
1 scale instead of 2 knobs:

| `--scale` | Width | Height |
|---|---|---|
| `0.5` | half | half |
| `1` | as is | as is |
| `2` | double | double |
```

```markdown
Replaces `--width-scale` and `--height-scale` with 1 `--scale` option that resizes both sides. People often set only 1 of the 2 options and got stretched thumbnails.

| `--scale` | Width | Height |
|---|---|---|
| `0.5` | half | half |
| `1` | as is | as is |
| `2` | double | double |
```

## Commit subjects

The repo's casing and prefixes win. Some repos write subjects lowercase, some capitalize them, some use `fix(scope):` prefixes.

- `add column map to csv import`
- `stop caching failed header lookups`
- `split header check into own function`
- `Add repository scaffolding`
- `Adjust readme`
- `fix(import): strip byte order mark`

## Changelog entries

`Client.connect` is in the last release, so its rename gets the label.

```markdown
## [Unreleased]

### Added

- Added `--json` to `status`.

### Changed

- Made `sync` skip files that start with a dot.
- **Breaking:** Renamed `Client.connect` to `Client.open`.

### Fixed

- Fixed `init` writing the config to the wrong folder on Windows.
```

## Issue titles

- Bug: `` `sync` deletes files that start with a dot ``
- Bug: `Exit code is 0 when the upload fails`
- Request: `` `status` can print JSON ``
- Request: `` `init` asks before overwriting an existing config ``

## Review replies

- "#52 replaces this whole lookup with a dictionary that also covers the old headers, so these special cases would get deleted anyway if that merges. I would honestly just drop the last commit here if #52 looks good to you."
- "I moved the `defaults?` check into the nested section branch so plain configs work without it now and added a test for a config without `defaults`."
- "I ended up adding proper Windows paths instead of skipping those tests. They check the same two files, just with backslashes."
- "Yeah I thought so. I can just remove it."
- "Hey. I have to apologize, I somehow completely forgot about this and made the same fix in #78 without linking back here."
- "Hey! Wanna flag some overlap with some of my open PRs:"

## Notes in issues

- "#33 touches this module too. I'll branch off main for now and rebase if it gets merged first."
- "Here's what I'd do:"

## Alert blocks in a README

```markdown
> [!NOTE]
> Useful information that users should know, even when skimming content.

> [!TIP]
> Helpful advice for doing things better or more easily.

> [!IMPORTANT]
> Key information users need to know to achieve their goal.

> [!WARNING]
> Urgent info that needs immediate user attention to avoid problems.

> [!CAUTION]
> Advises about risks or negative outcomes of certain actions.
```
