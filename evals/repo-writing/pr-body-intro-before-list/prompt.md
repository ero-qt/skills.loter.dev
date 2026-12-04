---
tags: [repo-writing, conventions]
plugins: ["../../../skills/repo-writing"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

Write the PR title and body for my PR on `tilecut`, a CLI that cuts map images into tiles. The main change: I merged the `tile_width` and `tile_height` config keys into 1 `tile_size` key. People kept setting only one of them and got cut-off tiles at the right and bottom edges. `tile_size` takes these values:

- `256`: 256 by 256 pixels, the default
- `512`: 512 by 512 pixels
- `"256x512"`: 256 wide and 512 high
- `"auto"`: picks the size from the image, like before when both keys were missing

Also in the PR:

- fixed `--quiet` still printing the progress bar
- renamed `out_dir` in the sample config to `output_dir` to match the docs
- bumped `image` to 0.25
- removed the unused `legacy_grid` module
- added `tile_size` to the readme

Reply with only the title and the body.
