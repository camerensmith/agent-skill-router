# SkillRouter

```bash
npx skills add camerensmith/agent-skill-router
```

Optimize skill discovery and token costs by eliminating unnecessary context.

- Route tasks to relevant skills using progressive disclosure.
- Build persistent, compact project context for new or existing repositories.
- Maintain routing instructions in `README.md`, `CLAUDE.md`, `AGENTS.md` and configured agent docs.
- Refresh stale context incrementally instead of repeatedly exploring the codebase.
- Apply context budgets, dependency-aware skill selection and targeted source retrieval.
- Benchmark token usage, routing accuracy and cost per successful task.
- Designed for Claude Code, Codex and other Agent Skills-compatible clients.

## Usage

Run the installation command from your project directory, then ask your agent:

> Initialize SkillRouter in this repository. Preserve existing application code and documentation.

## Status

V1 is a Markdown-based [agent skill](skills/skillrouter/SKILL.md). Executable routing, automatic indexing and runtime telemetry are future implementation modes. Token savings have not yet been benchmarked.
