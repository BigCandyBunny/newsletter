import re
import shutil
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markdown_it import MarkdownIt
from markupsafe import Markup
from premailer import transform as premailer_transform

from schema import ResearchBundle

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
