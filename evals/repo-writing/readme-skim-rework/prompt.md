---
tags: [repo-writing, conventions]
plugins: ["../../../skills/repo-writing"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

Make this readme easier to skim. Reply with the new `readme.md`, and if you move parts into other files, give those files too.

```markdown
# pagewatch

pagewatch is a small command line tool that we wrote because we wanted an easy way to keep an eye on web pages and find out when something on them changes, which is useful for things like price drops, new releases or changes to documentation that you care about.

## Getting started

In order to use pagewatch, you will first need to have Python 3.11 or newer installed on your computer. Once you have Python, you can install pagewatch from PyPI by running pip install pagewatch in your terminal. After the installation has finished, you can check that everything worked by running pagewatch --version, which should print the version number.

## How to use it

To watch a page, you run pagewatch add followed by the URL of the page that you want to watch, for example pagewatch add https://example.com/pricing. Then, whenever you want to check all of your pages for changes, you simply run pagewatch check, and the tool will download every page again, compare it to the copy it saved last time and print a short diff for every page that has changed since then. If you would rather only look at one part of a page, you can pass a CSS selector with the --select option, so that changes to ads or timestamps elsewhere on the page are ignored.

## Setting up a development environment

If you would like to contribute, clone the repository, create a virtual environment with python -m venv .venv, activate it and then run pip install -e .[dev] to get all the dependencies you need for development. You can run the tests with pytest and the linter with ruff check.

## Hosting

We also run pagewatch on a small server so that it checks our pages every hour. To do the same, you can add a cron entry like 0 * * * * pagewatch check --mail me@example.com to your crontab, and make sure the server can send mail through a local SMTP server on port 25, otherwise the mail option will not work.

## License

pagewatch is released under the MIT license.
```
