# Agent skills

The workshop's agent skills, one folder each: `<skill-name>/SKILL.md`, with optional `references/`, `assets/` and
`scripts/` next to it ([the format](https://agentskills.io/specification)).

This folder is where GitHub Copilot looks. The other agents find the same skills through links:

| Agent | Reads | Here |
|---|---|---|
| GitHub Copilot (VS Code, CLI, cloud agent) | `.github/skills/` | this folder |
| Claude Code | `.claude/skills/` | a link to this folder |
| OpenAI Codex, Cursor, Gemini CLI | `.agents/skills/` | a link to this folder |

On Windows, git only checks the links out as links when symlinks are enabled (`git config core.symlinks true`
before cloning, or Developer Mode). Copilot doesn't need them.
