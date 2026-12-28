#!/usr/bin/env python3
"""Checks the front matter of every skill against the limits of the Agent Skills specification.

GitHub Copilot ignores a skill whose description is too long, and other agents load it without a
word. So this check is the only place where the fault shows.

usage: bin/check-front-matter.py [folder with the skills, default: skills]
"""
import pathlib
import sys

import yaml

# https://agentskills.io/specification
LIMITS = {"name": 64, "description": 1024, "compatibility": 500}
REQUIRED = ("name", "description")


def front_matter(skill):
    lines = skill.read_text(encoding="utf-8").split("\n")
    if lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError("it has no front matter")
    fields = yaml.safe_load("\n".join(lines[1:lines.index("---", 1)]))
    if not isinstance(fields, dict):
        raise ValueError("its front matter has no keys")
    return fields


def problems(skill):
    try:
        fields = front_matter(skill)
    except (ValueError, yaml.YAMLError) as error:
        return [f"cannot be read: {error}"]
    found = [f"'{key}' is missing" for key in REQUIRED if not fields.get(key)]
    for key, limit in LIMITS.items():
        length = len(str(fields.get(key) or ""))
        if length > limit:
            found.append(f"'{key}' has {length} characters, {limit} are allowed. Take out {length - limit}.")
    if fields.get("name") and fields["name"] != skill.parent.name:
        found.append(f"'name' is '{fields['name']}', but the folder is '{skill.parent.name}'")
    return found


def main():
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).parent.parent / "skills")
    skills = sorted(root.glob("*/SKILL.md"))
    if not skills:
        sys.exit(f"No skill found below {root}")
    failed = False
    for skill in skills:
        found = problems(skill)
        failed = failed or bool(found)
        for problem in found:
            print(f"{skill}: {problem}")
    if failed:
        sys.exit(1)
    print(f"The front matter of {len(skills)} skills keeps the limits.")


if __name__ == "__main__":
    main()
