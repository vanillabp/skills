![VanillaBP](https://raw.githubusercontent.com/vanillabp-blueprints/.github/main/profile/vanillabp-headline.png)

# VanillaBP agent skills

[![Apache License V.2](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](./LICENSE)

Skills which teach an AI coding agent how to build business process applications with
[VanillaBP](https://www.vanillabp.io). They follow the
[Agent Skills specification](https://agentskills.io/specification). So the same files work in
Claude Code, GitHub Copilot, VS Code, Cursor, OpenAI Codex, Gemini CLI and the other agents
which support the standard.

1. [Installing](#installing)<br>
   Three ways to put the skills where your agent reads them.
2. [Using them](#using-them)<br>
   The skills load by themselves when a task matches, and some agents let you call them by name.
3. [Where the knowledge comes from](#where-the-knowledge-comes-from)<br>
   The repositories and wikis the skills link instead of copying them.
4. [Contributing](#contributing)<br>
   Where a change belongs, and how to check it before a pull request.
5. [Noteworthy and contributors](#noteworthy-and-contributors)<br>
   Who develops VanillaBP.
6. [License](#license)<br>
   The license of this repository.

| Skill | What it does |
|---|---|
| [`vanillabp`](skills/vanillabp) | Builds a new application from a BPMN model, or adds a BPMN scenario to an existing one. It picks the matching [blueprints](https://github.com/vanillabp-blueprints) and combines them |
| [`vanillabp-upgrade-v1-to-v2`](skills/vanillabp-upgrade-v1-to-v2) | Looks through a VanillaBP 1 project for everything the upgrade to version 2 touches, then applies it |
| [`vanillabp-under-load`](skills/vanillabp-under-load) | Puts an application or a BPMN model under load. It asks for what the model does not say, writes a load profile next to the BPMN, generates a load project after the blueprint [`module-under-load`](https://github.com/vanillabp-blueprints/blueprints/tree/main/blueprints-modules/module-under-load), runs it once at a small size and names the setting which ran out first |
| [`business-cockpit`](skills/business-cockpit) | Leads a question about the [Business Cockpit](https://github.com/vanillabp/business-cockpit) to the page which answers it: reporting from a workflow module, serving a user task form, and running a cockpit. For a cockpit of your own it points to the skill `business-cockpit-creator` |
| [`business-cockpit-upgrade-to-blocking`](skills/business-cockpit-upgrade-to-blocking) | Looks through a customized [Business Cockpit](https://github.com/vanillabp/business-cockpit) application for everything the move from reactive WebFlux to blocking Spring MVC on virtual threads touches, then applies it |
| [`business-cockpit-creator`](skills/business-cockpit-creator) | Generates a Business Cockpit that fits your tech stack, as two repositories: the user interface in the web framework you choose, with its dev shells, and the backend on the business-cockpit library with login, list controllers and a docker-compose file. It interviews you first, plans the work as small stories in the repository, builds them one by one and checks the result against a versioned checklist |

Each skill names the versions it was written for in the field `compatibility` of its front matter.
The skills for VanillaBP itself are written for VanillaBP 2.0, and the skills for the Business
Cockpit for Business Cockpit 1.0. The skills change more often than VanillaBP and the cockpit are
released. So this repository has no releases, and `gh skill install` takes the newest state.

The skills link the reference documentation instead of copying it. So an agent which uses them
reads the current wiki, not an old copy. Where a skill and the documentation disagree, the
documentation wins.

## Installing

### With the GitHub CLI

Needs `gh` 2.90 or later.

```bash
gh skill install vanillabp/skills --all               # into the current project
gh skill install vanillabp/skills --all --scope user  # for every project
gh skill install vanillabp/skills vanillabp           # just one of them
```

`gh skill install` picks the directory your agent reads. Name it explicitly with `--agent`, for
example `--agent claude-code`, `--agent github-copilot` or `--agent cursor`. Later,
`gh skill update` pulls newer versions, and `gh skill list` shows what is installed.

### With the skills registry

```bash
npx skills add vanillabp/skills
```

### By hand

Copy the directories below `skills/` into the place your agent reads. The usual ones are:

| Agent | Project scope | User scope |
|---|---|---|
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| GitHub Copilot, VS Code | `.github/skills/` or `.agents/skills/` | `~/.copilot/skills/` |
| Cursor | `.cursor/skills/` | |
| OpenAI Codex | `.codex/skills/` or `.agents/skills/` | `~/.codex/skills/` |
| Several agents together | `.agents/skills/` | `~/.agents/skills/` |

## Using them

The skills load themselves when a task matches their description. So in most cases there is
nothing to call. Some agents let you name a skill directly. There `/vanillabp`,
`/vanillabp-upgrade-v1-to-v2`, `/vanillabp-under-load`, `/business-cockpit`,
`/business-cockpit-upgrade-to-blocking` and `/business-cockpit-creator` do that.

Give the agent the BPMN model when the task is about a process. The skills refuse to invent
one. The general skill picks the blueprints it copies from by the element types the model
really contains.

## Where the knowledge comes from

| Source | What it carries |
|---|---|
| [Blueprints](https://github.com/vanillabp-blueprints) | one application you can run per aspect, listed in a catalogue for machines |
| [Platform wiki](https://github.com/vanillabp/adapter-platform-integration/wiki) | concepts, workflow modules, platform integration, configuration |
| [spi-for-java](https://github.com/vanillabp/spi-for-java) | the annotations and interfaces applications use |
| the wiki of each [BPMS adapter](https://github.com/vanillabp/adapter-platform-integration/wiki/BPMS-adapters) | everything specific to one engine |
| [business-cockpit](https://github.com/vanillabp/business-cockpit) | the cockpit container, its extension points, and how a customized cockpit is built |

These skills are for people who build applications with VanillaBP. Skills for working on
VanillaBP itself live in
[development-workspace](https://github.com/vanillabp/development-workspace).

## Contributing

Issues and pull requests are welcome here. A change to how VanillaBP itself works belongs in
the repository which documents it. The skill follows afterwards.

Check a change before you open a pull request:

```bash
gh skill publish --dry-run
```

[`CONTRIBUTING.md`](./CONTRIBUTING.md) says the rest: how to try out a skill before you propose
it, and what to ask before a change.

## Noteworthy and contributors

VanillaBP was developed by [Phactum](https://www.phactum.at) with the intention of giving back
to the community as it has benefited from the community in the past.

## License

Copyright 2026 Phactum Softwareentwicklung GmbH

Licensed under the Apache License, Version 2.0.
