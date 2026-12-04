# Findings

An L change, a port or a new dependency gets a findings file in this form. Keep the parts in this order and fill in each part with short lines. When a part is empty, write `none` under its heading.

## Form

````markdown
# <branch>

## Question

<what has to be decided, in 1 line>

## Sources

| Where | Date | Finding |
|---|---|---|
| <a place from §2 of the skill, 1 row each> | <date of the source, or the day you checked it when it doesn't have one> | <what it showed, or "nothing found"> |

## Prior art

<what the prior art does, quoted or linked>

## Reuse

| Way | Lines | Dependency | Verdict |
|---|---|---|---|
| <a package, the platform or by hand> | <about how many> | <the package and version, or none> | <use or not, and why> |

## Design

<the chosen shape, with the declaration or the call>

- <each other way>: <why it lost>

## Limits and deviations

- <each limit or deviation from the platform default>: <the hard need, or "needs a yes">

## Open decisions

- <each open decision, asked as 1 question>

## Plan input

1. `<commit subject>` (<size>): first failing test `<name>`
````

## Example

A made-up Python CLI, `shipit`, that should read settings from a `.env` file next to its config.

````markdown
# feat-dotenv

## Question

How `shipit` reads `.env` files and where their values go between the config file and the environment.

## Sources

| Where | Date | Finding |
|---|---|---|
| user's rules | 2026-11-20 | agents file asks for a note in the PR for every new runtime dependency |
| prior art | 2026-11-20 | nothing found, `shipit` never read `.env` |
| sibling code | 2026-11-20 | `config.load()` already merges the file and `os.environ`, environment wins |
| packages | 2026-11-20 | `python-dotenv` is maintained and `dotenv_values()` returns a dict without changing `os.environ` |
| platform | 2026-11-20 | the standard library doesn't read `.env` |
| docs and skills | 2026-11-20 | `python-dotenv` docs cover quotes, `export` lines and `${VAR}` expansion |
| house style | 2026-11-20 | lowercase subjects, changelog in Keep a Changelog form |
| common practice | 2026-11-20 | Docker Compose and `python-dotenv` both let real environment variables win over the file |
| open PRs and issues | 2026-11-20 | nothing found |

## Prior art

None in `shipit`. Docker Compose lets values set in the shell override values from the `.env` file.

## Reuse

| Way | Lines | Dependency | Verdict |
|---|---|---|---|
| `python-dotenv` | about 10 | `python-dotenv` | use, it covers quotes, `export` and expansion |
| by hand | about 120 | none | no, the quoting and expansion rules alone are most of it |

## Design

`config.load(path, env_file=".env")` reads the file with `dotenv_values()` and merges it between the config file and `os.environ`.

- Load into `os.environ` with `load_dotenv()`: child processes would also see the values, but the user only asked for `shipit` to read them.

## Limits and deviations

- none

## Open decisions

- Should a missing `.env` file stay silent, like Docker Compose, or print a note with `--verbose`?

## Plan input

1. `add .env values between config file and environment` (L): first failing test `test_env_file_value_loses_to_environment`
2. `add --env-file option` (S): first failing test `test_env_file_option_reads_other_path`
````
