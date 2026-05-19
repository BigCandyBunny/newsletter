import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_cli_rerender_path(tmp_path: Path):
    out_dir = tmp_path / "outputs"
    result = subprocess.run(
        [
            sys.executable,
            "newsletter.py",
            "ignored topic",
            "--re-render",
            "samples/sample_research.json",
            "--output-dir",
            str(out_dir),
        ],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, f"stderr={result.stderr}\nstdout={result.stdout}"

    issue_dirs = [p for p in out_dir.iterdir() if p.is_dir()]
    assert len(issue_dirs) == 1, f"expected exactly one issue dir, got {issue_dirs}"
    issue = issue_dirs[0]

    assert (issue / "standalone.html").exists(), "missing standalone.html"
    assert (issue / "email.html").exists(), "missing email.html"

    pngs = list((issue / "images").glob("*.png")) if (issue / "images").exists() else []
    assert len(pngs) >= 1, f"expected at least one chart PNG, got {pngs}"


def _make_capturing_research(captured: dict, sample_research_json: str):
    from schema import ResearchBundle

    def fake_research(topic, *, depth="medium", model=None, effort=None, client=None):
        captured["topic"] = topic
        captured["depth"] = depth
        captured["model"] = model
        captured["effort"] = effort
        return ResearchBundle.model_validate_json(sample_research_json)

    return fake_research


def test_cli_passes_depth_to_research(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, sample_research_json: str):
    import research as research_module

    captured: dict = {}
    monkeypatch.setattr(research_module, "research", _make_capturing_research(captured, sample_research_json))

    import newsletter

    rc = newsletter.main(
        ["my topic", "--depth", "deep", "--output-dir", str(tmp_path / "out")]
    )
    assert rc == 0
    assert captured["topic"] == "my topic"
    assert captured["depth"] == "deep"


def test_cli_model_opus_maps_to_full_id(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, sample_research_json: str):
    import research as research_module

    captured: dict = {}
    monkeypatch.setattr(research_module, "research", _make_capturing_research(captured, sample_research_json))

    import newsletter

    rc = newsletter.main(
        ["topic", "--model", "opus", "--output-dir", str(tmp_path / "out")]
    )
    assert rc == 0
    assert captured["model"] == "claude-opus-4-7", (
        f"--model opus should map to claude-opus-4-7, got {captured['model']!r}"
    )


def test_cli_model_default_is_sonnet(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, sample_research_json: str):
    import research as research_module

    captured: dict = {}
    monkeypatch.setattr(research_module, "research", _make_capturing_research(captured, sample_research_json))

    import newsletter

    rc = newsletter.main(["topic", "--output-dir", str(tmp_path / "out")])
    assert rc == 0
    assert captured["model"] == "claude-sonnet-4-6", (
        f"default --model should be sonnet → claude-sonnet-4-6, got {captured['model']!r}"
    )


def test_cli_effort_propagates(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, sample_research_json: str):
    import research as research_module

    captured: dict = {}
    monkeypatch.setattr(research_module, "research", _make_capturing_research(captured, sample_research_json))

    import newsletter

    rc = newsletter.main(
        ["topic", "--effort", "high", "--output-dir", str(tmp_path / "out")]
    )
    assert rc == 0
    assert captured["effort"] == "high", (
        f"--effort high should propagate, got {captured['effort']!r}"
    )


def test_cli_effort_default_is_none(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, sample_research_json: str):
    import research as research_module

    captured: dict = {}
    monkeypatch.setattr(research_module, "research", _make_capturing_research(captured, sample_research_json))

    import newsletter

    rc = newsletter.main(["topic", "--output-dir", str(tmp_path / "out")])
    assert rc == 0
    assert captured["effort"] is None, (
        f"default --effort should be None (omit output_config), got {captured['effort']!r}"
    )


def test_cli_pdf_flag_calls_render_pdf(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """--pdf should invoke render_pdf() on the produced output dir."""
    import newsletter
    import render

    captured: dict = {}

    def fake_render_pdf(out_dir):
        captured["out_dir"] = out_dir
        pdf = out_dir / "newsletter.pdf"
        pdf.write_bytes(b"%PDF-fake")  # plausible stand-in
        return pdf

    monkeypatch.setattr(render, "render_pdf", fake_render_pdf)
    monkeypatch.setattr(newsletter, "render_pdf", fake_render_pdf)

    rc = newsletter.main([
        "ignored",
        "--re-render", "samples/sample_research.json",
        "--output-dir", str(tmp_path / "out"),
        "--pdf",
    ])
    assert rc == 0
    assert "out_dir" in captured, "render_pdf was not called with --pdf flag"
    assert (captured["out_dir"] / "newsletter.pdf").exists()


def test_cli_no_pdf_by_default(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """Without --pdf, render_pdf must not be called."""
    import newsletter
    import render

    called = {"n": 0}

    def boom(out_dir):
        called["n"] += 1
        raise AssertionError("render_pdf should not be called without --pdf flag")

    monkeypatch.setattr(render, "render_pdf", boom)
    monkeypatch.setattr(newsletter, "render_pdf", boom, raising=False)

    rc = newsletter.main([
        "ignored",
        "--re-render", "samples/sample_research.json",
        "--output-dir", str(tmp_path / "out"),
    ])
    assert rc == 0
    assert called["n"] == 0
