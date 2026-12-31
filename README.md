# SkillRouter

```bash
npx skills add camerensmith/agent-skill-router
```

- Offline skill ranking and dependency expansion.
- Persistent project fingerprints and agent-maintained context.
- Idempotent Markdown instruction injection with preview.
- Estimated metadata token savings and labeled routing recall.
- No Python packages or application runtime dependencies.

## Usage

Ask your agent to initialize SkillRouter, or run the bundled CLI (Python 3.9+). From a clone, use:

```bash
python3 skills/skillrouter/scripts/skillrouter.py index --skills .agents/skills
python3 skills/skillrouter/scripts/skillrouter.py route 'improve character animation'
python3 skills/skillrouter/scripts/skillrouter.py inject
python3 skills/skillrouter/scripts/skillrouter.py inject --apply
python3 skills/skillrouter/scripts/skillrouter.py refresh
```

For installed skills, substitute the actual installed script path. Use `--project PATH` before a command to target another repository. Repeat `--skills` for multiple roots. Benchmark with `benchmark dataset.json`, where the dataset is an array of objects with `query` and `expected` (skill names).

V2 uses local lexical ranking and file fingerprints. Project summaries are agent-maintained; actual billed savings are not yet measured. Host auto-discovery is unchanged unless you configure a separate skill library. See [SKILL.md](skills/skillrouter/SKILL.md).
