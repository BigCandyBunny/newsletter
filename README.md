# Newsletter

A CLI that turns a topic string into a polished, citation-grounded newsletter issue. You give it a topic; it researches via Anthropic's `web_search`, then produces:

- A styled standalone HTML page you can open in a browser
- A Gmail-targeted email HTML you can paste into a compose window
- Plotly chart PNGs as infographics
- A cached `research.json` so you can re-render the design without paying for research again

## Setup

One-time. From the project directory:

```bash
uv sync                   # installs Python deps from pyproject.toml
cp .env.example .env      # then open .env and fill in ANTHROPIC_API_KEY
```

Get an API key at https://console.anthropic.com. Requires Python 3.11+ (tested on 3.13).

## Your first run

```bash
uv run python newsletter.py "Norway's residential heat pump adoption" --open
```

Takes 1-3 minutes. While research runs you'll see a spinner with an elapsed-second counter (e.g. `⠹ Researching 'Norway's residential heat pump adoption' (model=sonnet, depth=medium) (47s)`) so you know it's actually working. When done, the standalone HTML opens in your default browser.

Every run also prints a clickable `file://` URL on the last line — **Cmd+click** it in Terminal.app, iTerm2, or VS Code's integrated terminal to open the standalone HTML in your default browser. Use `--open` to skip the click and auto-open instead.

Output lands in `outputs/<topic-slug>-<YYYY-MM-DD>/`:

```
outputs/norway-s-residential-heat-pump-adoption-2026-05-19/
├── standalone.html       # pretty version — open in browser
├── email.html            # Gmail-ready — paste into compose
├── theme.css             # styles (referenced by standalone.html)
├── research.json         # the structured bundle Claude returned
└── images/               # chart PNGs referenced by both HTMLs
    ├── chart_0_0.png
    └── chart_2_0.png
```

## Common workflows

### Iterate on design without re-researching

Once you have a `research.json`, you can re-render the HTML, email, and charts as many times as you want for free. Useful for tweaking the template or CSS:

```bash
uv run python newsletter.py "ignored" --re-render outputs/norway-s-residential-heat-pump-adoption-2026-05-19/research.json
```

The `topic` positional argument is required by argparse but unused when `--re-render` is set.

### Use Opus for flagship issues

Sonnet 4.6 is the default — cheaper, perfectly good prose. For issues where voice or deep synthesis matter, escalate to Opus 4.7:

```bash
uv run python newsletter.py "your important topic" --model opus --effort high
```

### Lighter or heavier research

`--depth` controls how many web_search calls the model is allowed to make:

```bash
uv run python newsletter.py "topic" --depth shallow   # ~3 searches, fast/cheap
uv run python newsletter.py "topic" --depth medium    # ~8 searches, default
uv run python newsletter.py "topic" --depth deep      # ~15 searches, most thorough
```

### Skip the email variant

```bash
uv run python newsletter.py "topic" --skip-email
```

### Also produce an A4 PDF

```bash
uv run python newsletter.py "topic" --pdf
```

Adds `newsletter.pdf` next to `standalone.html` in the issue folder. PDF is rendered via headless Chrome (Brave / Chromium / Edge also work), so it matches the standalone HTML faithfully — same fonts, colors, charts, and citation pills. A4 page size is set via the `@page` CSS rule in `theme.css`. If no Chromium-family browser is installed, the run fails with a clear error suggesting File → Print → Save as PDF as a manual fallback. Also works with `--re-render` if you want to add a PDF to an existing issue without re-researching.

## All flags

| Flag | Values | Default | Effect |
|---|---|---|---|
| `topic` (positional) | string | — | Your newsletter topic |
| `--re-render PATH` | path to a `research.json` | off | Skip the API call; render from a cached bundle |
| `--depth` | `shallow` / `medium` / `deep` | `medium` | Caps web_search calls at 3 / 8 / 15 |
| `--model` | `sonnet` / `opus` | `sonnet` | Which Claude model to use for research |
| `--effort` | `low` / `medium` / `high` / `max` | not set | Thinking depth (omit to use model default) |
| `--output-dir PATH` | path | `./outputs` | Where issue folders are written |
| `--skip-email` | flag | off | Only produce `standalone.html` |
| `--pdf` | flag | off | Also render `newsletter.pdf` (A4) via headless Chrome |
| `--open` | flag | off | Open `standalone.html` in default browser when done |

## Rough cost per issue

Very rough — depends on the topic, how much search-result content the model pulls in, and how deeply it thinks.

| Setup | Approximate cost |
|---|---|
| Sonnet + shallow | $0.05 – $0.15 |
| Sonnet + medium (default) | $0.10 – $0.30 |
| Sonnet + deep | $0.20 – $0.50 |
| Opus + medium | $0.20 – $0.50 |
| Opus + deep + `--effort high` | $0.50 – $1.50 |

The system prompt is cached, so consecutive runs within ~5 minutes get a small additional discount on the cached portion.

## Troubleshooting

**`AuthenticationError` / 401**
`ANTHROPIC_API_KEY` isn't set. Confirm `.env` contains `ANTHROPIC_API_KEY=sk-ant-...` and that it sits in the project root next to `newsletter.py`.

**`ResearchError: ResearchBundle validation failed after 2 attempts`**
Rare. The model already retries once internally. If it happens twice on the same topic, the topic may need rephrasing (too vague, no real evidence to find, etc.).

**Standalone HTML loads but fonts look generic**
`standalone.html` pulls Inter and Source Serif Pro from Google Fonts. Offline, you'll see system-font fallbacks — functional, just less polished.

**Charts don't appear**
`uv pip install kaleido==0.2.1` (pinned in `pyproject.toml`; sometimes a version conflict with Plotly upgrades breaks it).

**Output goes somewhere unexpected**
`--output-dir` resolves relative to your current working directory, not to the script. Use an absolute path if you're running from elsewhere.

## Things this program does not do

- It doesn't send the email — `email.html` is for you to paste into Gmail.
- It doesn't publish to a blog or CMS.
- It doesn't fact-check Claude's findings. Every stat card and chart carries a `source_index` pointing at a real URL in `sources[]`, but spot-check the numbers against those URLs before publishing.

For internals (caching strategy, retry behavior, schema, TDD pattern) see `CLAUDE.md`.
