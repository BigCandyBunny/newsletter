@~/.claude/house/python.md        uv-only, ruff/pyright/pytest, style, the silent-success bug class
@~/.claude/house/git.md           commit format, never mention AI, README sync
@~/.claude/house/verification.md  evidence before assertions
@~/.claude/house/ci.md            one gate command, invoked by CI and the pre-push hook
@~/.claude/house/sdd.md           sprint specs
@~/.claude/house/enforcement.md   the hooks behind .claude/guard.toml

# newsletter

## 1. What this repo is

A CLI that researches a topic through the Anthropic SDK and renders it as a newsletter issue —
standalone HTML and an email-safe variant, with generated charts. User-facing usage lives in
`README.md`; this file is for working on the code.

"Done" is not "the tests pass". The suite mocks the Anthropic client entirely, so prompt, voice and
caching changes are invisible to it — those are verified by running a real issue and reading the
output.

## 2. Layout and commands

```
newsletter.py       # CLI entry point (argparse + orchestration)
schema.py           # Pydantic models + slugify()
research.py         # Anthropic SDK call: cached system prompt, web_search, retry-once
render.py           # Jinja2 + premailer; widont on body markdown
charts.py           # ChartSpec → Plotly figure → PNG via Kaleido
templates/          # standalone.html.j2, email.html.j2
static/theme.css    # CSS variables, dark mode, citation pills
samples/            # sample_research.json — test fixture + --re-render dev path
tests/              # 35 tests; mocks the Anthropic client, never hits the API
outputs/            # generated issues (gitignored)
```

```bash
uv sync                                       # install
make check                                    # THE gate: 39 tests
uv run --frozen python newsletter.py "..."    # run the CLI
```

Python 3.11+.

## 3. Internals worth knowing

**System-prompt caching (`research.py`).** The system prompt is ~5,300 tokens — enough to clear the
4,096-token minimum — and carries `cache_control: {"type": "ephemeral"}`. Tools render *before*
system in the cached prefix, so `web_search.max_uses` varies by depth and **each depth gets its own
cache entry**. Cache invalidators to avoid: `datetime.now()` in the prompt, non-deterministic JSON
(hence `sort_keys=True`), and reordering or appending to the tools list.

**Validation retry.** `research()` makes up to two attempts. On the first `ValidationError` it
appends the bad assistant content plus a correction message carrying the literal error, then calls
again with the system prompt still cached. A second failure raises `ResearchError`.

**Voice guide lives in the system prompt.** Modern tech-blog tone. Voice changes are *empirical*:
edit the guide, run a real issue, and inspect `outputs/.../research.json` to confirm the shift
actually landed. Do not report a voice change as done from a diff alone.

**Widont (`render.py`).** Short connectors (`and`, `all`, `but`, `or`, `the`, `of`, …) are bound to
the next word with `\xa0` after markdown rendering so they cannot be orphaned at line-end. Scoped to
body markdown only — TL;DR bullets, deck and stat-card labels use CSS `text-wrap: pretty` instead.

## 4. Deviations from the house rules

None. `house/python.md`'s strict TDD is the standing rule here — one test, red, implement, green,
then the next; do not queue tests ahead of implementation.
