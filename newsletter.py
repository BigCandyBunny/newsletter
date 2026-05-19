import argparse
import sys
import webbrowser
from pathlib import Path

from charts import render_chart_png
from render import render_email, render_standalone
from schema import ResearchBundle

MODEL_ALIASES = {
    "sonnet": "claude-sonnet-4-6",
    "opus": "claude-opus-4-7",
}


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
    p.add_argument("--open", action="store_true", dest="open_after",
                   help="Open standalone.html in the default browser when done")
    args = p.parse_args(argv)

    if args.re_render:
        bundle = ResearchBundle.model_validate_json(args.re_render.read_text(encoding="utf-8"))
    else:
        from research import research
        bundle = research(
            args.topic,
            depth=args.depth,
            model=MODEL_ALIASES[args.model],
            effort=args.effort,
        )

    out = build(bundle, args.output_dir, skip_email=args.skip_email)

    if args.open_after:
        webbrowser.open(f"file://{(out / 'standalone.html').resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
