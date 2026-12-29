# Upgrading a generated user interface

*Part of the description in [`../SKILL.md`](../SKILL.md).*

A later version of this skill brings a new reference. `reference-1.0.0.md` stays next to the current
`reference-1.1.0.md` for that. An agent
who upgrades a generated user interface does this:

1. Read the reference version at the top of the project's `CHECKLIST.md`.
2. Diff `reference-<old>.md` against `reference-<new>.md`. The ids show what is new, what changed
   and what was removed.
3. Apply only that difference to the project and to its `CHECKLIST.md`. The `CUST-` items stay as
   they are.
4. Ask the interview questions that are new in this version: those whose id has no section in
   `INTERVIEW.md` yet, see
   [interview.md](interview.md#a-newer-version-of-the-skill).

Do this as a plan of stories, not in one go, see
[Update jobs](working-in-stories.md#update-jobs).
