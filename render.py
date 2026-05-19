import re
import shutil
import subprocess
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markdown_it import MarkdownIt
from markupsafe import Markup
from premailer import transform as premailer_transform

from schema import ResearchBundle

CHROMIUM_CANDIDATES = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
)

PROJECT_ROOT = Path(__file__).resolve().parent
TEMPLATES_DIR = PROJECT_ROOT / "templates"
STATIC_DIR = PROJECT_ROOT / "static"

_md = MarkdownIt("commonmark", {"breaks": True, "linkify": True})

_SHORT_CONNECTORS = r"(?:and|all|but|or|the|of|in|on|at|to|for|a|an|is|are|as|by)"
_ORPHAN_RE = re.compile(rf"\b({_SHORT_CONNECTORS})(\s+)", re.IGNORECASE)
_TAG_SPLIT_RE = re.compile(r"(<[^>]+>)")
_NBSP = " "


def _protect_orphans(html: str) -> str:
    parts = _TAG_SPLIT_RE.split(html)
    return "".join(
        part if part.startswith("<") else _ORPHAN_RE.sub(lambda m: m.group(1) + _NBSP, part)
        for part in parts
    )


def _render_markdown(text: str) -> Markup:
    rendered = _md.render(text or "")
    return Markup(_protect_orphans(rendered))


_env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    autoescape=select_autoescape(["html"]),
    trim_blocks=True,
    lstrip_blocks=True,
)
_env.filters["markdown"] = _render_markdown


def render_standalone(bundle: ResearchBundle, out_dir: Path) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    html = _env.get_template("standalone.html.j2").render(bundle=bundle)
    out_path = out_dir / "standalone.html"
    out_path.write_text(html, encoding="utf-8")
    theme_src = STATIC_DIR / "theme.css"
    if theme_src.exists():
        shutil.copy(theme_src, out_dir / "theme.css")
    return out_path


def render_email(bundle: ResearchBundle, out_dir: Path) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    raw = _env.get_template("email.html.j2").render(bundle=bundle)
    inlined = premailer_transform(raw, remove_classes=False, keep_style_tags=False)
    out_path = out_dir / "email.html"
    out_path.write_text(inlined, encoding="utf-8")
    return out_path


def find_chromium() -> str | None:
    """Return the absolute path to an installed Chromium-family browser, or None."""
    for candidate in CHROMIUM_CANDIDATES:
        if Path(candidate).is_file():
            return candidate
    return None


def _chromium_pdf_command(chrome: str, html_path: Path, pdf_path: Path) -> list[str]:
    """Build the headless-chrome argv that renders standalone.html → newsletter.pdf."""
    return [
        chrome,
        "--headless",
        "--disable-gpu",
        "--no-pdf-header-footer",
        "--virtual-time-budget=10000",  # wait up to 10s for fonts + external resources
        "--run-all-compositor-stages-before-draw",
        f"--print-to-pdf={pdf_path}",
        f"file://{html_path}",
    ]


def render_pdf(out_dir: Path) -> Path:
    """Render standalone.html in out_dir to newsletter.pdf via headless Chrome (A4 via @page CSS)."""
    out_dir = Path(out_dir)
    html_path = (out_dir / "standalone.html").resolve()
    if not html_path.exists():
        raise FileNotFoundError(f"standalone.html missing in {out_dir} — render it first")
    chrome = find_chromium()
    if chrome is None:
        raise RuntimeError(
            "No Chromium-family browser found (looked for Chrome, Brave, Chromium, Edge in /Applications). "
            "Install Chrome, or open standalone.html in any browser and use File → Print → Save as PDF."
        )
    pdf_path = out_dir / "newsletter.pdf"
    subprocess.run(_chromium_pdf_command(chrome, html_path, pdf_path), check=True, capture_output=True)
    return pdf_path
