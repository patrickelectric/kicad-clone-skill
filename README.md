# kicad-clone-skill

A skill for designing KiCad boards for JLCPCB: parts, schematic, placement,
routing, checks, production files, cost and a showcase page, with the scripts that check each step.

## Install

> Note: Just ask your agent to install it for you, or..

Link the repository into the skill directory of your agent:

```sh
ln -s <path-to-skill> ~/.cursor/skills/kicad-clone-skill
ln -s <path-to-skill> ~/.claude/skills/kicad-clone-skill
```

The scripts run with [uv](https://docs.astral.sh/uv/) and need `kicad-cli` on the `PATH`. The ones under
`scripts/pcbnew/` run with KiCad's own Python through `scripts/pcbnew/kicad-python.sh`.

## Use

Start from [SKILL.md](SKILL.md). Every JLCPCB limit and house value is in [profile.toml](profile.toml), with its
source and the date it was checked. For a new project:

```sh
cp templates/gitignore <repo>/.gitignore
scripts/jlc_setup.py <repo>/<board>/<board>.kicad_pro
```
