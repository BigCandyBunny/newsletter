import html as html_lib
from pathlib import Path

import pytest

from render import _chromium_pdf_command, render_email, render_pdf, render_standalone
from schema import ResearchBundle


def test_standalone_contains_headline(tmp_path: Path, sample_research_json: str):
    bundle = ResearchBundle.model_validate_json(sample_research_json)
    out_dir = tmp_path / "issue"
    render_standalone(bundle, out_dir)
    html = (out_dir / "standalone.html").read_text(encoding="utf-8")
    assert bundle.headline in html


def test_standalone_renders_all_stat_cards(tmp_path: Path, sample_research_json: str):
    bundle = ResearchBundle.model_validate_json(sample_research_json)
    out_dir = tmp_path / "issue"
    render_standalone(bundle, out_dir)
    rendered = html_lib.unescape((out_dir / "standalone.html").read_text(encoding="utf-8"))
    cards = [c for s in bundle.sections for c in s.stat_cards]
    assert cards, "fixture must include at least one stat card for this test to be meaningful"
    for card in cards:
        assert card.value in rendered, f"missing stat card value: {card.value!r}"
        assert card.label in rendered, f"missing stat card label: {card.label!r}"


def test_standalone_renders_sources_with_links(tmp_path: Path, sample_research_json: str):
    bundle = ResearchBundle.model_validate_json(sample_research_json)
    out_dir = tmp_path / "issue"
    render_standalone(bundle, out_dir)
    rendered = (out_dir / "standalone.html").read_text(encoding="utf-8")
    assert bundle.sources, "fixture must include at least one source"
    for i, source in enumerate(bundle.sources):
        assert f'href="{source.url}"' in rendered, f"source URL not in an <a href>: {source.url}"
        assert f'id="src-{i}"' in rendered, f'missing footnote anchor id="src-{i}"'


def test_email_html_has_no_style_tags(tmp_path: Path, sample_research_json: str):
    bundle = ResearchBundle.model_validate_json(sample_research_json)
    out_dir = tmp_path / "issue"
    render_email(bundle, out_dir)
    rendered = (out_dir / "email.html").read_text(encoding="utf-8").lower()
    assert "<style" not in rendered, "premailer should have stripped all <style> blocks after inlining"


def test_email_html_uses_table_layout(tmp_path: Path, sample_research_json: str):
    bundle = ResearchBundle.model_validate_json(sample_research_json)
    out_dir = tmp_path / "issue"
    render_email(bundle, out_dir)
    rendered = (out_dir / "email.html").read_text(encoding="utf-8").lower()
    assert "<table" in rendered, "Gmail-targeted email must use table layout for reliable rendering"


def test_charts_cite_sources(tmp_path: Path, sample_research_json: str):
    bundle = ResearchBundle.model_validate_json(sample_research_json)
    out_dir = tmp_path / "issue"
    render_standalone(bundle, out_dir)
    rendered = (out_dir / "standalone.html").read_text(encoding="utf-8")
    charts = [c for s in bundle.sections for c in s.charts]
    assert charts, "fixture must have charts"
    for chart in charts:
        assert (
            f'href="#src-{chart.source_index}"' in rendered
        ), f"chart missing citation link to #src-{chart.source_index}"


def test_stat_cards_cite_sources(tmp_path: Path, sample_research_json: str):
    bundle = ResearchBundle.model_validate_json(sample_research_json)
    out_dir = tmp_path / "issue"
    render_standalone(bundle, out_dir)
    rendered = (out_dir / "standalone.html").read_text(encoding="utf-8")
    cards = [c for s in bundle.sections for c in s.stat_cards]
    assert cards, "fixture must have stat cards"
    for card in cards:
        assert (
            f'href="#src-{card.source_index}"' in rendered
        ), f"stat card missing citation link to #src-{card.source_index}"


def test_standalone_renders_chart_images(tmp_path: Path, sample_research_json: str):
    bundle = ResearchBundle.model_validate_json(sample_research_json)
    out_dir = tmp_path / "issue"
    render_standalone(bundle, out_dir)
    rendered = (out_dir / "standalone.html").read_text(encoding="utf-8")
    expected_refs = [
        f"images/chart_{s_i}_{c_i}.png"
        for s_i, section in enumerate(bundle.sections)
        for c_i, _ in enumerate(section.charts)
    ]
    assert expected_refs, "fixture must include at least one chart"
    for ref in expected_refs:
        assert ref in rendered, f"missing chart image reference: {ref}"


def test_standalone_renders_deck(tmp_path: Path, sample_research_json: str):
    bundle = ResearchBundle.model_validate_json(sample_research_json)
    out_dir = tmp_path / "issue"
    render_standalone(bundle, out_dir)
    rendered = html_lib.unescape((out_dir / "standalone.html").read_text(encoding="utf-8"))
    assert bundle.deck in rendered, f"deck missing from standalone: {bundle.deck!r}"


def test_standalone_renders_body_markdown(tmp_path: Path, sample_research_json: str):
    bundle = ResearchBundle.model_validate_json(sample_research_json)
    out_dir = tmp_path / "issue"
    render_standalone(bundle, out_dir)
    rendered = (out_dir / "standalone.html").read_text(encoding="utf-8")
    # Sample has **Claude Code** etc. in body_markdown — should become <strong>.
    assert "<strong>Claude Code</strong>" in rendered, "**bold** should render as <strong>"
    assert "**Claude Code**" not in rendered, "literal markdown asterisks should not leak through"


def test_standalone_renders_tldr_bullets(tmp_path: Path, sample_research_json: str):
    bundle = ResearchBundle.model_validate_json(sample_research_json)
    out_dir = tmp_path / "issue"
    render_standalone(bundle, out_dir)
    rendered = html_lib.unescape((out_dir / "standalone.html").read_text(encoding="utf-8"))
    assert bundle.tldr_bullets, "fixture must include at least one tldr bullet"
    for bullet in bundle.tldr_bullets:
        assert bullet in rendered, f"missing tldr bullet: {bullet!r}"


def test_render_pdf_raises_when_no_chromium(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sample_research_json: str):
    bundle = ResearchBundle.model_validate_json(sample_research_json)
    out_dir = tmp_path / "issue"
    render_standalone(bundle, out_dir)  # so standalone.html exists

    import render
    monkeypatch.setattr(render, "find_chromium", lambda: None)

    with pytest.raises(RuntimeError, match=r"(?i)chromium|chrome|browser"):
        render_pdf(out_dir)


def test_chromium_pdf_command_shape():
    cmd = _chromium_pdf_command(
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        Path("/issue/standalone.html"),
        Path("/issue/newsletter.pdf"),
    )
    assert cmd[0].endswith("Google Chrome"), f"argv[0] should be the chrome binary, got {cmd[0]!r}"
    assert any("--headless" in a for a in cmd), f"missing --headless in {cmd!r}"
    assert any(a.startswith("--print-to-pdf=") and a.endswith("/issue/newsletter.pdf") for a in cmd), (
        f"missing --print-to-pdf=<pdf> in {cmd!r}"
    )
    assert any(a.startswith("file://") and a.endswith("/issue/standalone.html") for a in cmd), (
        f"missing file:// URL for the html input in {cmd!r}"
    )


def test_email_renders_chart_images(tmp_path: Path, sample_research_json: str):
    bundle = ResearchBundle.model_validate_json(sample_research_json)
    out_dir = tmp_path / "issue"
    render_email(bundle, out_dir)
    rendered = (out_dir / "email.html").read_text(encoding="utf-8")
    expected_refs = [
        f"images/chart_{s_i}_{c_i}.png"
        for s_i, section in enumerate(bundle.sections)
        for c_i, _ in enumerate(section.charts)
    ]
    assert expected_refs, "fixture must include at least one chart"
    for ref in expected_refs:
        assert ref in rendered, f"missing chart image in email: {ref}"
