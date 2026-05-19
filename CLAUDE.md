# CLAUDE.md — newsletter

Topic-to-newsletter CLI. Give it a topic; it researches via Anthropic's `web_search` tool and produces a styled standalone HTML, a Gmail-targeted email HTML, infographics, and a cached `research.json` for cheap re-rendering.

## Setup

```bash
pip install -e .           # installs deps from pyproject.toml
cp .env.example .env       # then fill in ANTHROPIC_API_KEY
```

Python 3.11+ required. Tested on 3.13.

## Commands

```bash
# Full pipeline — research + render
python newsletter.py "your topic"

# Cheaper / faster — re-render an existing issue without paying for research
python newsletter.py "ignored" --re-render samples/sample_research.json

# Flags
--depth shallow|medium|deep      # caps web_search to 3/8/15 calls; default medium
--model sonnet|opus              # Claude model: sonnet (default, $3/$15 per 1M) or opus ($5/$25)
--effort low|medium|high|max     # thinking depth; omit for model default
--output-dir PATH                # where to write issue folders; default ./outputs
--skip-email                     # only produce standalone.html
--open                           # open standalone.html in the default browser when done
```

Each run writes `outputs/<slug>-<YYYY-MM-DD>/` containing `research.json`, `standalone.html`, `email.html`, `theme.css`, and chart PNGs under `images/`.

## Layout

```
newsletter.py              # CLI entry point — argparse + orchestration
schema.py                  # Pydantic models: ResearchBundle, Section, StatCard, ChartSpec, Source + slugify()
research.py                # Anthropic SDK call with cached system prompt, web_search, retry-once on ValidationError
render.py                  # Jinja2 + premailer; widont/orphan-protection on body markdown
charts.py                  # ChartSpec → Plotly figure → PNG via Kaleido
templates/
  standalone.html.j2       # Modern tech-blog layout (Google Fonts + theme.css)
  email.html.j2            # Table-layout Gmail-safe; <style> block inlined by premailer
static/theme.css           # CSS variables, dark mode, section/stat-card styles, citation pills
samples/sample_research.json   # Test fixture; also useful for design iteration via --re-render
tests/                     # pytest — 35 tests covering schema, charts, render, research, CLI
outputs/                   # generated issues (gitignored)
```

## Testing

```bash
pytest                     # full suite (~30s; ~6s of that is Kaleido cold start)
pytest tests/test_research.py -v
```

The project uses strict TDD: write one test, run it red, implement, run it green, then the next test. Don't queue multiple tests ahead of the implementation. Tests mock the Anthropic client; no API calls happen during the suite.

## Caching (`research.py`)

The system prompt is ~5,300 tokens (substantial enough to clear Opus 4.7's 4096-token cache minimum) and carries `cache_control: {"type": "ephemeral"}`. Tools render before system in the cached prefix, so `web_search.max_uses` varies by depth and each depth gets its own cache entry — fine in practice.

Things that would silently invalidate the cache: interpolating `datetime.now()` / per-request IDs into the system prompt, non-deterministic JSON serialization (we use `sort_keys=True`), reordering or adding to the tools list. Don't do those.

To verify hits after a real run, inspect `response.usage.cache_read_input_tokens` (not yet surfaced anywhere — easy add).

## Retry behavior

`research()` makes up to two attempts. On the first `ValidationError` it appends the bad assistant content + a correction message containing the literal validation error, then calls again with the system prompt still cached. If the second response also fails, it raises `ResearchError`.

## Style / voice

The system prompt encodes a "modern tech-blog" voice (Stripe/Vercel/Linear vibe): confident, evidence-grounded, active voice, short paragraphs, no hedging filler. If you change the voice guide, run a real issue and inspect `outputs/.../research.json` to confirm Claude actually shifts — prompt-tuning is empirical.
