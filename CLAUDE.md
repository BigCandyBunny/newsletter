# CLAUDE.md — newsletter

User-facing usage lives in `README.md`. This file is for working on the code.

## Layout

```
newsletter.py       # CLI entry point (argparse + orchestration)
schema.py           # Pydantic models + slugify()
research.py         # Anthropic SDK call: cached system prompt, web_search, retry-once
render.py           # Jinja2 + premailer; widont on body markdown
charts.py           # ChartSpec → Plotly figure → PNG via Kaleido
templates/          # standalone.html.j2, email.html.j2
static/theme.css    # CSS variables, dark mode, citation pills
samples/            # sample_research.json — test fixture + --re-render dev path
tests/              # pytest, 35 tests, mocks Anthropic client (no real API calls)
outputs/            # generated issues (gitignored)
```

## Development workflow

Package manager is **uv**, not pip:

```bash
uv sync                              # install all deps from pyproject.toml
uv add <pkg>                         # add a new dep
uv run pytest                        # run tests
uv run python newsletter.py "..."    # run the CLI
```

Strict TDD on this codebase: write one test, run it red, implement, run it green, then the next test. Don't queue tests ahead of implementation. The Anthropic client is mocked in `test_research.py` / `test_newsletter.py` so the suite never hits the API.

## Internals worth knowing

**System-prompt caching (`research.py`).** The system prompt is ~5,300 tokens — substantial enough to clear Opus 4.7's 4,096-token minimum — and carries `cache_control: {"type": "ephemeral"}`. Tools render before system in the cached prefix, so `web_search.max_uses` varies by depth and each depth gets its own cache entry. Cache invalidators to avoid: `datetime.now()` in the prompt, non-deterministic JSON (we use `sort_keys=True`), reordering or adding to the tools list.

**Validation retry.** `research()` makes up to two attempts. On the first `ValidationError` it appends the bad assistant content + a correction message containing the literal error, then calls again with the system prompt still cached. On a second failure it raises `ResearchError`.

**Voice guide is in the system prompt.** Modern tech-blog tone (Stripe / Vercel / Linear vibe). Voice changes are empirical — modify the guide, run a real issue, inspect `outputs/.../research.json` to confirm the shift actually landed.

**Widont (`render.py`).** Common short connectors (`and`, `all`, `but`, `or`, `the`, `of`, …) are bound to the next word with `\xa0` after markdown rendering, so they can't be orphaned at line-end. Scoped to body markdown only — TL;DR bullets, deck, and stat-card labels rely on CSS `text-wrap: pretty` instead.
