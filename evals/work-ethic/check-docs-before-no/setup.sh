mkdir -p docs/bundlr
cat > docs/bundlr/usage.md <<'MD'
# bundlr usage

bundlr build <folder> -o <archive>

Builds a zip archive of the folder.
MD
cat > docs/bundlr/options.md <<'MD'
# bundlr options

- `-o <archive>`: where the archive goes.
- `--skip <glob>`: leaves out every file that matches the glob. Repeat it for more patterns.
- `--level <0-9>`: the compression level.
MD
