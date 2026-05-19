import argparse
import sys
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path

from charts import render_chart_png
from render import render_email, render_pdf, render_standalone
from schema import ResearchBundle

MODEL_ALIASES = {
    "sonnet": "claude-sonnet-4-6",
    "opus": "claude-opus-4-7",
}


class Spinner:
    """Terminal spinner that runs in a daemon thread and auto-disables when stderr isn't a TTY."""

    FRAMES = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
    INTERVAL = 0.1

    def __init__(self, label: str = "Working"):
        self.label = label
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._start = 0.0

    def __enter__(self) -> "Spinner":
        if not sys.stderr.isatty():
            return self  # silent in pipes / test capture
        self._start = time.monotonic()
        self._thread = threading.Thread(target=self._spin, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._thread is None:
            return
        self._stop.set()
        self._thread.join(timeout=0.5)
        elapsed = time.monotonic() - self._start
        mark = "✓" if exc_type is None else "✗"
        sys.stderr.write(f"\r{mark} {self.label} ({elapsed:.1f}s){' ' * 20}\n")
        sys.stderr.flush()

    def _spin(self) -> None:
        i = 0
        while not self._stop.is_set():
            elapsed = time.monotonic() - self._start
            frame = self.FRAMES[i % len(self.FRAMES)]
            sys.stderr.write(f"\r{frame} {self.label} ({elapsed:.0f}s)")
            sys.stderr.flush()
            i += 1
            self._stop.wait(self.INTERVAL)


def file_url(path: Path) -> str:
    """Produce a clickable file:// URL (Cmd-click in macOS Terminal.app / iTerm2 / VS Code)."""
    return "file://" + urllib.parse.quote(str(path.resolve()))


def issue_dir(base: Path, bundle: ResearchBundle) -> Path:
    day = bundle.generated_at.date().isoformat()
    return base / f"{bundle.slug}-{day}"


def render_charts(bundle: ResearchBundle, out_dir: Path) -> int:
    images_dir = out_dir / "images"
    count = 0
    for s_i, section in enumerate(bundle.sections):
        for c_i, chart in enumerate(section.charts):
            render_chart_png(chart, images_dir / f"chart_{s_i}_{c_i}.png")
            count += 1
    return count


def build(bundle: ResearchBundle, output_dir: Path, *, skip_email: bool) -> Path:
    out = issue_dir(output_dir, bundle)
    out.mkdir(parents=True, exist_ok=True)
    (out / "research.json").write_text(bundle.model_dump_json(indent=2), encoding="utf-8")
    n_charts = render_charts(bundle, out)
    render_standalone(bundle, out)
    if not skip_email:
        render_email(bundle, out)
    print(f"Wrote {out} ({n_charts} chart PNGs)")
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Topic-to-newsletter automation")
    p.add_argument("topic", help="Newsletter topic (ignored when --re-render is used)")
    p.add_argument("--re-render", type=Path, metavar="PATH",
                   help="Skip research; load a research.json bundle and render it")
    p.add_argument("--output-dir", type=Path, default=Path("outputs"))
    p.add_argument("--depth", choices=["shallow", "medium", "deep"], default="medium")
    p.add_argument("--model", choices=list(MODEL_ALIASES.keys()), default="sonnet",
                   help="Which Claude model to use: sonnet (cheaper, default) or opus (best quality)")
    p.add_argument("--effort", choices=["low", "medium", "high", "max"], default=None,
                   help="Thinking depth / token spend trade-off; omit to use model defaults")
    p.add_argument("--skip-email", action="store_true")
    p.add_argument("--pdf", action="store_true",
                   help="Also render an A4 PDF (newsletter.pdf) via headless Chrome")
    p.add_argument("--open", action="store_true", dest="open_after",
                   help="Open standalone.html in the default browser when done")
    args = p.parse_args(argv)

    if args.re_render:
        bundle = ResearchBundle.model_validate_json(args.re_render.read_text(encoding="utf-8"))
    else:
        from research import research
        with Spinner(f"Researching '{args.topic}' (model={args.model}, depth={args.depth})"):
            bundle = research(
                args.topic,
                depth=args.depth,
                model=MODEL_ALIASES[args.model],
                effort=args.effort,
            )

    out = build(bundle, args.output_dir, skip_email=args.skip_email)
    standalone_url = file_url(out / "standalone.html")
    print(f"Open in browser: {standalone_url}")

    if args.pdf:
        pdf_path = render_pdf(out)
        print(f"PDF (A4): {file_url(pdf_path)}")

    if args.open_after:
        webbrowser.open(standalone_url)
    return 0


if __name__ == "__main__":
    sys.exit(main())
