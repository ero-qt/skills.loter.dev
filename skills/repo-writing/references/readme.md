# Readmes

A reader opens a readme to find out what the project is and how to use it, and they skim. The readmes of similar projects and the repo's own docs win over the defaults here.

## Shape

The parts go in this order. Leave out what doesn't apply.

1. The name as the `#` title.
2. 1 sentence about what it is.
3. The link to the live thing (the site, the package page, the latest release) when there is one.
4. A short feature list whose items share 1 form.
5. The install command.
6. The shortest example that works, with its output in a block right after it.
7. 1 section per feature that needs its own example, with the code first. A flag that its row in the options table explains doesn't get a section.
8. Options as a table with name, default and effect, sorted by name, with each short form next to its long form.
9. License.

Contributor setup, hosting and security reports each go in their own file, next to the repo's other docs. The readme links each of them in 1 line.

## Headings

- A heading makes sense on its own, in the outline too: "Configure the cache", not "More options".
- A task heading is a plain verb: "Install", "Build", "Use".

## Commands

- Commands only in fenced blocks with a language (`sh`, `powershell`), never inside a sentence.
- 1 block per path: 1 for installing from the registry, another for building from source.
- Variants get `#` notes in 1 form:

```sh
doccheck build        # builds every target
doccheck build web    # builds only the web target
```

## Prerequisites

Either a bare list of linked tools with their versions, without a reason per tool:

- [Node.js](https://nodejs.org) 22 or newer
- [pnpm](https://pnpm.io) 9

Or an alert block with the install command:

```markdown
> [!IMPORTANT]
> Needs [uv](https://docs.astral.sh/uv/): `pipx install uv`
```

## Tables

- A table when the rows share a form and the reader compares them, like options, platforms or commands. Never a table with a sentence in every cell.
- Several commands in 1 cell are split with `<br/>`, each in its own code span: `` `make` <br/> `make install` ``.
- A few words per cell. The details go in a paragraph under the table.

## Notes and diagrams

- 1 caveat per file in a note block (`> [!NOTE]`, `> [!IMPORTANT]`, `> [!WARNING]`). A longer explanation goes behind a link.
- A diagram only when it shows what text can't, like the messages between 3 services.
- Present state only. Never what used to work, what's planned or why another tool fails.

## Before and after

Wordy, 81 words:

```markdown
## Getting started

To get started with doccheck, you'll first need to make sure that Node.js is installed on your machine, since the tool runs on Node. Once that's done, you can install the package globally using npm. After the installation finishes, you can run the tool by pointing it at a folder. It will then go through every Markdown file it finds in that folder and print a list of any problems it comes across, along with the file and line.
```

Glanceable, 6 words outside the code blocks:

````markdown
## Install

- [Node.js](https://nodejs.org) 20 or newer

```sh
npm install -g doccheck
```

## Use

```sh
doccheck docs/
```

```text
docs/setup.md:12  heading level skips from 1 to 3
docs/api.md:40    link target not found: #options
```
````
