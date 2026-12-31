# Contributing

This repository holds the agent skills for building applications with
[VanillaBP](https://www.vanillabp.io). They follow the
[Agent Skills specification](https://agentskills.io/specification). So one skill is a directory
below `skills/`, with a `SKILL.md` and the reference pages it links. The skills are for people
who build applications. Skills for working on VanillaBP itself live in
[development-workspace](https://github.com/vanillabp/development-workspace).

There is no Java here. [`README.md`](./README.md) says what each skill does, how it is
installed and where its knowledge comes from. Read it first. [`AGENTS.md`](./AGENTS.md) holds
the rule for how we write, in the form an agent reads.

A skill links the documentation instead of copying it. This repository stands on that rule. An
agent which reads a skill should end up in the current wiki, not in a copy of it from the day
the skill was written. Where a skill and the documentation disagree, the documentation is
right, and the skill is the defect.

## From a bug to a pull request

Found a bug? You can hand it to a coding agent.

1. Clone [`development-workspace`](https://github.com/vanillabp/development-workspace) with
   `git clone --recurse-submodules`. It holds the VanillaBP repositories side by side. Its
   `.claude/skills` folder holds the skills Claude Code reads when it starts at the root of the
   workspace.
2. Start your coding agent at the root of the workspace and describe the bug: what you did, what
   you expected and what happened instead.
3. The agent builds a scenario which reproduces the bug, looks for the cause and fixes it. Then it
   pushes a branch to your fork and opens a pull request from there.
4. The VanillaBP team reviews the pull request and merges it.

You need a GitHub account, the GitHub CLI logged in with `gh auth login`, a fork of the repository
you change (the agent can create it with `gh repo fork`), and Java 21, Maven and Docker for the
build. The submodules are cloned over SSH. If GitHub has no SSH key of yours, run
`git config --global url."https://github.com/".insteadOf "git@github.com:"` before you clone. If
the bug is in a repository the workspace does not hold, the agent clones it next to the others.
Before it opens the pull request, the agent follows the `CONTRIBUTING.md` and the `AGENTS.md` of
the repository it changes, where it has one. The two Camunda adapters live in the Camunda Community
Hub, which asks you to sign its contributor license agreement on your first pull request there.

## Changing a skill and checking it

A change is a text change: `SKILL.md`, a page below `references/`, or both. The front matter
carries the name, the description an agent matches a task against, the license, and in
`compatibility` the versions of VanillaBP or of the Business Cockpit the skill is written for.
When a skill starts to describe a newer version, change that field in the same pull request. The
description decides whether a skill is loaded at all. So a change to it is a change to
behaviour.

Check it before you open a pull request:

```bash
gh skill publish --dry-run
```

That needs `gh` 2.90 or later. It reports what a publish would do, without doing it.

Then check the limits of the front matter:

```bash
bin/check-front-matter.py
```

A `description` has at most 1024 characters. GitHub Copilot ignores a skill with a longer one. The
first command only warns about it, this one fails. It needs Python 3 with PyYAML, and every pull
request runs it as well. The rule is in [`AGENTS.md`](./AGENTS.md), under `The front matter has
limits`. This repository has no other build. So these two commands and your own reading are the
whole check.

The files below `skills/business-cockpit-creator/assets/jars` are the exception. A generated project
copies them unchanged, and they write a Java class file without a JDK. After a change there, compile
the source they write with `javac --release 17`, compare both class files with `javap -v -p`, and load
the written one with `java -Xverify:all`.

Then try the skill. Install it into a scratch project the way [`README.md`](./README.md)
describes. Give the agent a task the skill is meant for, and see whether it loads by itself. If
a skill only works when you name it by hand, its description has a problem.

## How we write

Most people who read this repository read English as a second language, and so does the maintainer.
Long sentences, rare words and stacked nouns slow them down. Write so that nobody has to read a
sentence twice.

Short main sentences, one thought each. One subordinate clause is enough. Active voice. The
common word instead of the rare one: `use` instead of `leverage`, `about` instead of
`regarding`, `so` instead of `consequently`, `has` instead of `possesses`. A technical term
stays a technical term, but say what it means the first time it turns up, and write an
abbreviation out once. If a sentence trips you up when you read it aloud, rewrite it.

An agent reads this text as well as a person, and both fall for the same thing: a sentence
which sounds right and says nothing. Nothing a program reads is renamed for the sake of
language, the name of a skill included, because installations and the registry point at it. The
full rule is in [`AGENTS.md`](./AGENTS.md), under `How we write`.

## What is asked before a change

A skill describes how VanillaBP works. If your change says something new about that, the change
belongs in the repository which documents it, the wiki or the blueprints. The skill follows
afterwards. If a skill teaches a rule nothing else states, the two start to drift apart there,
and the skill is the copy which goes out of date.

A new skill is the second question. Installations and the registry point at its name, and its
description decides which tasks reach it. So ask before you add one, not after.

A change which adds a message, a startup check or a new failure adds a row to the symptom list
of its product. Those lists are `skills/vanillabp/references/symptoms.md` for VanillaBP itself
and `skills/vanillabp/references/business-cockpit-symptoms.md` for the Business Cockpit. A row
says what the developer sees, what it is, and which section answers it. So write the wiki
section first and link it. Open the target and read it before you link it. A link to a page
which does not explain the message is worse than no link.

## Opening a pull request

Work on a branch of your own, and keep one subject per pull request. The description says what
changed and why it had to. Name the agent you tried the change with, because that is the only
evidence there is here.

### `main` or `main-next`

`main` describes the released versions, because `gh skill install` takes the skills from there. A
text about a version which is not released yet would give wrong advice to its readers.

- A change which is right for the released versions goes to `main`.
- A change about the next version branches off `main-next`, and its pull request goes to
  `main-next`. Say in the text from which version on it holds.

After a merge into `main`, `main` is merged into `main-next`, so that `main-next` always has both.
With the release, `main-next` is merged into `main`. Both use a merge commit.

## License

VanillaBP is published under the [Apache License, Version 2.0](./LICENSE). By contributing you
agree that your contribution is licensed the same way. [`NOTICE`](./NOTICE) names who holds the
copyright. Every `SKILL.md` carries the same license in its front matter.
